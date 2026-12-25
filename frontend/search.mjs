export function searchURL(query) {
  return "/tenders/search?" + new URLSearchParams({q:query.trim(), limit:"20"});
}
