// GET /api/currency : monnaie à afficher sur le site, d'après le pays du visiteur (Cloudflare).
// Même règle que la page de paiement Polar : le produit a un prix en EUR, USD et CHF (même chiffre),
// et les pays sans l'une de ces monnaies retombent sur la monnaie par défaut de l'organisation Polar : le dollar.
// taxIncluded : faux là où Polar ajoute la taxe au paiement.
const EUR = ["AT", "BE", "BG", "CY", "DE", "EE", "ES", "FI", "FR", "GR", "HR", "IE", "IT", "LT", "LU", "LV", "MT", "NL",
  "PT", "SI", "SK", // zone euro
  "AD", "MC", "SM", "VA", "ME", "XK", "AX", "BL", "GF", "GP", "MF", "MQ", "PM", "RE", "TF", "YT"]; // aussi en euros
const CHF = ["CH", "LI"];

export function onRequestGet({ request }) {
  const country = request.cf?.country ?? "";
  const currency = EUR.includes(country) ? "EUR" : CHF.includes(country) ? "CHF" : "USD";
  const taxIncluded = !["US", "CA"].includes(country);
  return new Response(JSON.stringify({ currency, taxIncluded }), {
    headers: { "content-type": "application/json", "cache-control": "private, no-store" },
  });
}
