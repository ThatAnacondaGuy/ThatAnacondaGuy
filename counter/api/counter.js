// Draws the visitor number on the five pixel snakes.
// The count itself is kept by Abacus, a free counting service, so there is no database to run.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

const HIT = 'https://abacus.jasoncameron.dev/hit/thatanacondaguy/github-profile';
const template = readFileSync(join(process.cwd(), 'template.svg'), 'utf8');

const DIGITS = [
  '01110 10001 10011 10101 11001 10001 01110', '00100 01100 00100 00100 00100 00100 01110',
  '01110 10001 00001 00110 01000 10000 11111', '11110 00001 00001 01110 00001 00001 11110',
  '00010 00110 01010 10010 11111 00010 00010', '11111 10000 11110 00001 00001 10001 01110',
  '01110 10000 10000 11110 10001 10001 01110', '11111 00001 00010 00100 01000 01000 01000',
  '01110 10001 10001 01110 10001 10001 01110', '01110 10001 10001 01111 00001 00001 01110',
].map((d) => d.split(' '));

function digit(n, cx, cy) {
  let d = '';
  DIGITS[n].forEach((row, j) => [...row].forEach((on, i) => {
    if (on === '1') d += `M${cx - 5 + i * 2} ${cy - 7 + j * 2}h2v2h-2z`;
  }));
  return `<path d="${d}" fill="#3a2c22"/>`;
}

// value is a number, or null when the count is unavailable: the snakes then hold blank cards.
export function draw(value) {
  const text = Number.isInteger(value) && value >= 0 ? String(Math.min(value, 99999)).padStart(5, '0') : '';
  return template.replace(/\{\{(\d),([\d.]+),([\d.]+)\}\}/g, (_, k, x, y) => (text ? digit(+text[k], +x, +y) : ''));
}

export async function GET() {
  let value = null;
  try {
    const res = await fetch(HIT, { signal: AbortSignal.timeout(2500) });
    if (res.ok) value = (await res.json()).value;
  } catch {
    // keep the picture working even when the count is not
  }
  return new Response(draw(value), {
    headers: {
      'Content-Type': 'image/svg+xml; charset=utf-8',
      'Cache-Control': 'no-cache, no-store, must-revalidate, max-age=0',
    },
  });
}
