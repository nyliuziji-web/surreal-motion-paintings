import { chromium } from 'playwright';
import { fileURLToPath } from 'node:url';

export const root = fileURLToPath(new URL('../', import.meta.url));

export function openBrowser() {
  return chromium.launch({
    channel: 'chrome',
    args: ['--force-color-profile=srgb', '--hide-scrollbars', '--disable-accelerated-2d-canvas'],
  });
}
