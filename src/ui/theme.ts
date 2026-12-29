import type { Settings } from '../game/types';

/** Light / dark look: `data-theme` on <html> drives the tokens in src/style.css. */
let choice: Settings['theme'] = 'light';
const system = matchMedia('(prefers-color-scheme: dark)');

function paint(): void {
  const dark = choice === 'dark' || (choice === 'auto' && system.matches);
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', dark ? '#121722' : '#9fd0ef');
}

export function applyTheme(theme: Settings['theme']): void {
  choice = theme;
  paint();
}

system.addEventListener('change', paint);
