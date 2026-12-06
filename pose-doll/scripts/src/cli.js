import fs from 'node:fs';
import { fileURLToPath } from 'node:url';

/** Match CLI entrypoints through symlinks (including macOS /tmp -> /private/tmp). */
export function isMain(moduleUrl, entry = process.argv[1]) {
  if (!entry) return false;
  try {
    return fs.realpathSync(entry) === fs.realpathSync(fileURLToPath(moduleUrl));
  } catch {
    return false;
  }
}
