export async function getForecast(city) {
  const url = `/api/forecast?city=${encodeURIComponent(city)}`;
  const res = await fetch(url);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `Request failed (${res.status})`);
  }
  return res.json();
}
