import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseStored } from '../lib/storage.ts';

test('parseStored reads string arrays and treats anything else as empty', () => {
  assert.deepEqual(parseStored('["https://a","https://b"]'), ['https://a', 'https://b']);
  assert.deepEqual(parseStored(null), []);
  assert.deepEqual(parseStored('not json'), []);
  assert.deepEqual(parseStored('{"a":1}'), []);
  assert.deepEqual(parseStored('["https://a",3,null]'), ['https://a']);
});
