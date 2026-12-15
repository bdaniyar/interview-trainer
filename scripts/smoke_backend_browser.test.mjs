import assert from 'node:assert/strict';
import test from 'node:test';
import { assertDemoStdout } from './smoke_backend_browser.mjs';

for (const [slug, lines, incorrect] of [
  ['threads', ['300'], '3000\n'],
  ['processes', ['[4, 9, 16]', '[]'], '[]\n[4, 9, 16]\n'],
  ['thread-pool', ['[450, 120]'], '[450, 120]\nnoise\n'],
]) {
  test(slug + ' checks every output line in order', () => {
    assertDemoStdout(slug, lines.join('\n'), lines);
    assertDemoStdout(slug, lines.join('\r\n') + '\r\n', lines);
    assert.throws(() => assertDemoStdout(slug, incorrect, lines), assert.AssertionError);
    assert.throws(() => assertDemoStdout(slug, lines.join('\n') + '\n\n', lines), assert.AssertionError);
  });
}
