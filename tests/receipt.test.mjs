import {test} from "node:test";
import assert from "node:assert/strict";
import {readReceipt} from "../web/receipt.mjs";
const annual = {1935:{},2008:{}};
test("accept only precise positive receipt thousandths and available CPI years", () => {
  const receipt = "#receipt=3151&from=1935&to=2008";
  assert.deepEqual(readReceipt(receipt,annual),{amount:3.151,from:"1935",to:"2008"});
  assert.equal(readReceipt(receipt.replace("2008","latest"),annual).to,"latest");
  for (const invalid of ["-2", "1.25", "12x", "0", "1e5", "999999999999999999"])
    assert.equal(readReceipt(receipt.replace("3151",invalid),annual),null);
  for (const year of ["2009","toString","1935-01"])
    assert.equal(readReceipt(receipt.replace("2008",year),annual),null);
});
