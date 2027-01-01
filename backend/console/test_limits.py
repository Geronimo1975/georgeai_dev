"""Daily usage limits of the console — always on fake or stubbed providers."""
import json
import os
from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from . import limits, llm
from .models import ConsoleUsage, Conversation, Message

API = "/api/console/v1"
ROOMY = {"CONSOLE_USER_DAILY_MESSAGES": 100, "CONSOLE_USER_DAILY_TOKENS": 10_000_000,
         "CONSOLE_DAILY_TOKENS": 100_000_000, "CONSOLE_HISTORY_CHARS": 120_000}


class StubProvider:
    """Streams ``chunks``, then reports ``usage`` or raises ``fail``."""
    name = "stub"

    def __init__(self, chunks=("Hello ", "world"), usage=(100, 20), fail=None, reasoning=0):
        self.chunks, self.usage, self.fail, self.reasoning = chunks, usage, fail, reasoning
        self.messages = None

    def stream(self, model, system, messages, result):
        self.messages = messages
        result.reasoning_chars = self.reasoning
        yield from self.chunks
        if self.fail:
            raise self.fail
        result.input_tokens, result.output_tokens = self.usage
        result.stop_reason = "end_turn"

    def title(self, text):
        return "Title"


@override_settings(SECURE_SSL_REDIRECT=False, **ROOMY)
@mock.patch.dict(os.environ, {"LLM_PROVIDER": "fake"})
class LimitTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(email="a@example.com", password="pw-123456!")
        self.other = User.objects.create_user(email="b@example.com", password="pw-123456!")
        self.client.force_login(self.user)
        self.conv = Conversation.objects.create(owner=self.user)

    def post(self, provider=None, conv=None, **payload):
        with mock.patch.object(llm, "get_provider", lambda model=None: provider or StubProvider()):
            return self.client.post(f"{API}/conversations/{(conv or self.conv).id}/messages",
                                    json.dumps(payload or {"content": "Hi"}), content_type="application/json")

    def send(self, provider=None, **payload):
        r = self.post(provider, **payload)
        self.assertEqual(r.status_code, 200)
        return b"".join(r.streaming_content).decode()

    def spend(self, user, tokens, **ago):
        row = ConsoleUsage.objects.create(user=user, model="m", input_tokens=tokens)
        if ago:
            ConsoleUsage.objects.filter(pk=row.pk).update(created_at=timezone.now() - timedelta(**ago))

    # ------------------------------------------------------------ refusing

    @override_settings(CONSOLE_USER_DAILY_MESSAGES=2)
    def test_message_limit_refuses_without_saving_the_turn(self):
        self.send()
        self.send()
        r = self.post()
        self.assertEqual(r.status_code, 429)
        self.assertEqual(r.json()["error"]["type"], "usage_limit")
        self.assertGreater(int(r["Retry-After"]), 0)
        self.assertEqual(self.conv.messages.count(), 4)
        self.assertEqual(ConsoleUsage.objects.count(), 2)

    @override_settings(CONSOLE_USER_DAILY_MESSAGES=1)
    def test_regenerate_counts_as_a_message(self):
        self.send()
        self.assertEqual(self.post(regenerate=True).status_code, 429)

    @override_settings(CONSOLE_USER_DAILY_MESSAGES=1)
    def test_deleting_the_chat_does_not_reset_the_limit(self):
        self.send()
        self.conv.delete()
        self.assertEqual(self.post(conv=Conversation.objects.create(owner=self.user)).status_code, 429)

    @override_settings(CONSOLE_USER_DAILY_TOKENS=20_000)
    def test_token_limit_is_per_user(self):
        self.spend(self.other, 19_999)
        self.send()
        self.spend(self.user, 19_999)
        self.assertEqual(self.post().status_code, 429)

    @override_settings(CONSOLE_DAILY_TOKENS=20_000)
    def test_global_limit_counts_everyone_even_deleted_accounts(self):
        self.spend(self.other, 19_999)
        self.other.delete()
        r = self.post()
        self.assertEqual(r.status_code, 429)
        self.assertEqual(r.json()["error"]["type"], "capacity_limit")

    @override_settings(CONSOLE_USER_DAILY_MESSAGES=1)
    def test_yesterday_does_not_count(self):
        self.spend(self.user, 5, days=1)
        self.send()

    @override_settings(CONSOLE_USER_DAILY_MESSAGES=0, CONSOLE_USER_DAILY_TOKENS=0, CONSOLE_DAILY_TOKENS=0)
    def test_zero_turns_a_limit_off(self):
        self.spend(self.user, 999_999_999)
        self.send()

    @override_settings(CONSOLE_USER_DAILY_TOKENS=15_000)
    def test_a_reply_still_streaming_holds_its_estimate(self):
        first = self.post()  # accepted, body not read yet
        self.assertEqual(first.status_code, 200)
        self.assertEqual(self.post().status_code, 429)
        b"".join(first.streaming_content)
        self.send()  # settled to the real 120 tokens, so there is room again

    # ------------------------------------------------------------ counting

    def test_finished_reply_is_charged_what_the_provider_reports(self):
        self.send()
        row = ConsoleUsage.objects.get()
        self.assertEqual((row.user, row.input_tokens, row.output_tokens), (self.user, 100, 20))

    def test_stopped_reply_is_charged_an_estimate(self):
        r = self.post(StubProvider(chunks=("x" * 300, "never read")))
        stream = r.streaming_content
        while b"event: delta" not in next(stream):
            pass
        # Not r.close(): on PostgreSQL that also closes the test case's connection.
        r._iterator.close()
        reply = Message.objects.get(role="assistant")
        self.assertEqual(reply.stop_reason, "user_cancelled")
        row = ConsoleUsage.objects.get()
        self.assertEqual(row.output_tokens, 100)
        self.assertGreater(row.input_tokens, 0)
        self.assertEqual((reply.input_tokens, reply.output_tokens), (row.input_tokens, row.output_tokens))

    def test_hidden_reasoning_is_charged_when_the_reply_is_cut(self):
        self.send(StubProvider(chunks=("abc",), fail=RuntimeError("cut"), reasoning=300))
        self.assertEqual(ConsoleUsage.objects.get().output_tokens, 101)

    def test_provider_failure_before_any_output_is_free(self):
        self.send(StubProvider(chunks=(), fail=RuntimeError("no credit")))
        self.assertFalse(ConsoleUsage.objects.exists())

    # ------------------------------------------------------------ history

    @override_settings(CONSOLE_HISTORY_CHARS=25)
    def test_old_turns_are_dropped_and_history_starts_with_the_user(self):
        self.send(StubProvider(chunks=("r" * 10,)), content="a" * 10)
        self.send(StubProvider(chunks=("s" * 10,)), content="b" * 10)
        p = StubProvider()
        self.send(p, content="c" * 10)
        # "s…" would still fit, but a history may not start with a reply.
        self.assertEqual([m["content"] for m in p.messages], ["c" * 10])
        self.assertEqual(self.conv.messages.count(), 6)  # nothing is deleted

    @override_settings(CONSOLE_HISTORY_CHARS=5)
    def test_the_new_message_is_always_sent_whole(self):
        p = StubProvider()
        self.send(p, content="c" * 50)
        self.assertEqual([m["content"] for m in p.messages], ["c" * 50])


class ProviderUsageTests(SimpleTestCase):
    def test_anthropic_input_includes_cached_tokens(self):
        usage = SimpleNamespace(input_tokens=10, output_tokens=5,
                                cache_creation_input_tokens=200, cache_read_input_tokens=None)
        stream = mock.MagicMock()
        stream.__enter__.return_value = SimpleNamespace(
            text_stream=iter(["Hi"]),
            get_final_message=lambda: SimpleNamespace(usage=usage, stop_reason="end_turn"))
        provider = llm.AnthropicProvider.__new__(llm.AnthropicProvider)
        provider.client = mock.Mock()
        provider.client.messages.stream.return_value = stream
        result = llm.StreamResult()
        self.assertEqual(list(provider.stream("m", "s", [], result)), ["Hi"])
        self.assertEqual((result.input_tokens, result.output_tokens), (210, 5))

    def test_deepseek_reports_hidden_reasoning(self):
        import httpx

        lines = [{"choices": [{"delta": {"reasoning_content": "think"}}]}, {"choices": [{"delta": {"content": "Hi"}}]}]
        body = "".join(f"data: {json.dumps(x)}\n\n" for x in lines) + "data: [DONE]\n\n"
        provider = llm.OpenAICompatibleProvider(
            "k", "https://x.test", transport=httpx.MockTransport(lambda r: httpx.Response(200, text=body)))
        result = llm.StreamResult()
        self.assertEqual(list(provider.stream("m", "s", [], result)), ["Hi"])
        self.assertEqual(result.reasoning_chars, 5)
