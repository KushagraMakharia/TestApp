import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
const source = await readFile(new URL('../Ecomm/static/shipping.js', import.meta.url), 'utf8');
const {shippingMessage} = await import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'));

test('delivery progress uses the same discounted basis as checkout policy', () => {
  assert.equal(shippingMessage({lines:[{}], subtotal:'80.00', discount:'8.00'}), 'You are $3.00 away from free delivery.');
});
