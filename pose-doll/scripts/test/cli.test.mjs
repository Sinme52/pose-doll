import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import { isMain } from '../src/cli.js';

test('CLI identity resolves both real and symlink entrypoint paths', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'pose-doll-cli-'));
  try {
    const real = path.join(dir, 'entry.mjs');
    const alias = path.join(dir, 'alias.mjs');
    fs.writeFileSync(real, '');
    fs.symlinkSync(real, alias);
    assert.equal(isMain(pathToFileURL(real), alias), true);
    assert.equal(isMain(pathToFileURL(alias), real), true);
    assert.equal(isMain(pathToFileURL(real), path.join(dir, 'missing.mjs')), false);
    assert.equal(isMain(pathToFileURL(real), ''), false);
  } finally {
    fs.rmSync(dir, { recursive: true });
  }
});

test('render CLI prints help through a symlinked directory', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'pose-doll-cli-'));
  try {
    const scripts = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
    const alias = path.join(dir, 'alias');
    fs.symlinkSync(scripts, alias, 'dir');
    const result = spawnSync(process.execPath, [path.join(alias, 'render.mjs'), '--help'], { encoding: 'utf8' });
    assert.equal(result.status, 0, result.stderr);
    assert.match(result.stdout, /Render pose JSON files/);
  } finally {
    fs.rmSync(dir, { recursive: true });
  }
});
