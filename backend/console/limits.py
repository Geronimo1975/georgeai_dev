"""Daily usage limits of the console: per user, and one cap for everybody.

The provider reports the real token count only when a reply ends. So each call
first reserves an estimate and corrects it afterwards; replies running in
parallel therefore can't slip past a limit together. If the process dies in the
middle, the estimate stays — the error is on the safe side.

Limits live in settings (``CONSOLE_*``), 0 turns one off. The day starts at
midnight in ``TIME_ZONE``. Not counted: the short call that titles a new chat.
"""
import zlib
from datetime import datetime, time, timedelta

from django.conf import settings
from django.db import connection
from django.db.models import Count, F, Q, Sum
from django.utils import timezone

from .llm import MAX_TOKENS
from .models import ConsoleUsage

CHARS_PER_TOKEN = 3  # low on purpose (English is ~4, German and Romanian less)


class LimitReached(Exception):
    def __init__(self, type_, message, retry_after):
        super().__init__(message)
        self.type, self.message, self.retry_after = type_, message, retry_after


def estimate_tokens(chars):
    return -(-chars // CHARS_PER_TOKEN)


def trim_history(messages):
    """The newest turns that fit in CONSOLE_HISTORY_CHARS, starting with a user
    turn. The last message is always kept whole."""
    limit = settings.CONSOLE_HISTORY_CHARS
    if not limit or not messages:
        return messages
    start, used = len(messages) - 1, len(messages[-1]["content"])
    while start and used + len(messages[start - 1]["content"]) <= limit:
        start -= 1
        used += len(messages[start]["content"])
    while start < len(messages) - 1 and messages[start]["role"] != "user":
        start += 1
    return messages[start:]


def reserve(user, model, system, messages):
    """Book the estimated cost of a call or raise ``LimitReached``.

    Must run inside a transaction: on PostgreSQL the lock is held until commit,
    so two requests can't both take the last free slot.
    """
    if connection.vendor == "postgresql":
        with connection.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(%s)", [zlib.crc32(b"console-usage")])
    input_estimate = estimate_tokens(len(system) + sum(len(m["content"]) for m in messages))
    needed = input_estimate + MAX_TOKENS

    midnight = timezone.make_aware(datetime.combine(timezone.localdate(), time.min))
    tokens, mine = F("input_tokens") + F("output_tokens"), Q(user=user)
    used = ConsoleUsage.objects.filter(created_at__gte=midnight).aggregate(
        all_tokens=Sum(tokens, default=0),
        my_tokens=Sum(tokens, filter=mine, default=0),
        my_messages=Count("id", filter=mine),
    )
    retry_after = int((midnight + timedelta(days=1) - timezone.now()).total_seconds()) + 1

    def over(limit, amount):
        return limit and amount > limit

    if (over(settings.CONSOLE_USER_DAILY_MESSAGES, used["my_messages"] + 1)
            or over(settings.CONSOLE_USER_DAILY_TOKENS, used["my_tokens"] + needed)):
        raise LimitReached("usage_limit", "You have reached today's usage limit. Please try again tomorrow.", retry_after)
    if over(settings.CONSOLE_DAILY_TOKENS, used["all_tokens"] + needed):
        raise LimitReached("capacity_limit", "The console has reached its capacity for today. Please try again tomorrow.",
                           retry_after)
    return ConsoleUsage.objects.create(user=user, model=model, input_tokens=input_estimate, output_tokens=MAX_TOKENS)


def settle(usage, result, text, status):
    """Replace the estimate with the real cost, also in ``result``.

    A stopped or cut reply has no final report, so what was streamed is counted.
    A call that failed before producing anything is free.
    """
    if status != "done":
        produced = len(text) + result.reasoning_chars
        if status == "error" and not produced and not result.input_tokens:
            usage.delete()
            return
        result.input_tokens = result.input_tokens or usage.input_tokens
        result.output_tokens = max(result.output_tokens, estimate_tokens(produced))
    usage.input_tokens, usage.output_tokens = result.input_tokens, result.output_tokens
    usage.save(update_fields=["input_tokens", "output_tokens"])
