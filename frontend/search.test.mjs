import test from "node:test";
import assert from "node:assert/strict";
import {searchURL} from "./search.mjs";
test("preserves German terms and encodes query parameters", () => {
  const url = new URL(searchURL("  Köln & Cloud  "), "http://localhost");
  assert.equal(url.pathname, "/tenders/search");
  assert.equal(url.searchParams.get("q"), "Köln & Cloud");
  assert.equal(url.searchParams.get("limit"), "20");
});
