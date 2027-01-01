# Export base / Baza exportului

EN: The design-tool files that no build layer regenerates (GeorgeAI.dc.html, the base
index.html, legal-data.js, services-data.js, support.js, assets/, older cinematic assets).
`frontend/build.sh --no-content` copies this folder into an absent/empty `frontend/dist`
and then applies every layer, so CI can build the live site from a clean checkout.
Snapshot taken from production on 2027-01-01; layers are idempotent, so these files
already contain injected markup that the build replaces in place.
A new design-tool export (.zip in frontend/src/export/) replaces this base; refresh it then.

RO: Fișierele din exportul de design pe care niciun layer nu le regenerează. Pe un checkout
curat (CI), `frontend/build.sh --no-content` copiază acest folder în `frontend/dist` și apoi
aplică toate layer-ele. Snapshot din producție, 2027-01-01. La un export nou, actualizează-l.
