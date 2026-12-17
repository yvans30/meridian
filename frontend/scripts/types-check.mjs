import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';

const target = 'src/app/api/schema.d.ts';
const committed = (() => {
  try {
    return readFileSync(target, 'utf8');
  } catch {
    return null;
  }
})();
execFileSync('npm', ['run', '--silent', 'types'], { stdio: 'inherit' });
if (committed !== readFileSync(target, 'utf8')) {
  console.error(`${target} is out of date with docs/api/openapi.json: run "npm run types" and commit it`);
  process.exit(1);
}
