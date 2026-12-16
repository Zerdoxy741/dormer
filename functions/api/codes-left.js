// Nombre de codes de réduction restants, pour la page /return/ (Cloudflare Pages Function : GET /api/codes-left).
// La clé Polar reste ici, côté serveur : variable secrète POLAR_DISCOUNTS_TOKEN du projet Pages
// (jeton d'organisation Polar avec la seule permission discounts:read). Réponse gardée 60 s en cache.
const DISCOUNT_ID = "06166272-6e97-4463-a655-8ebfecc97deb"; // DORMER25, voir data/i18n/return.json

const reply = (body, status, maxAge) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json", "cache-control": `public, max-age=${maxAge}` },
  });

export async function onRequestGet({ request, env, waitUntil }) {
  const cache = caches.default;
  const key = new Request(new URL("/api/codes-left", request.url).toString());
  const hit = await cache.match(key);
  if (hit) return hit;
  if (!env.POLAR_DISCOUNTS_TOKEN) return reply({ error: "not configured" }, 503, 60);
  let d;
  try {
    const r = await fetch(`https://api.polar.sh/v1/discounts/${DISCOUNT_ID}`, {
      headers: {
        authorization: `Bearer ${env.POLAR_DISCOUNTS_TOKEN}`,
        accept: "application/json",
        "polar-version": "2026-10", // figée, comme dans pro-price.js
      },
    });
    if (!r.ok) return reply({ error: `polar ${r.status}` }, 502, 30);
    d = await r.json();
  } catch {
    return reply({ error: "polar unreachable" }, 502, 30);
  }
  const now = Date.now();
  const active = (!d.starts_at || Date.parse(d.starts_at) <= now) && (!d.ends_at || Date.parse(d.ends_at) > now);
  const max = d.max_redemptions ?? 0;
  const res = reply({ left: Math.max(0, max - (d.redemptions_count ?? 0)), max, active }, 200, 60);
  waitUntil(cache.put(key, res.clone()));
  return res;
}
