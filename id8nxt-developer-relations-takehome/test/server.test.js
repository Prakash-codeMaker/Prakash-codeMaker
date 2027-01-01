import test from 'node:test';
import assert from 'node:assert/strict';
import { createAppServer } from '../server.js';

test('static server serves the app and task module', async (t) => {
  const server = createAppServer();
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise((resolve, reject) => server.close((error) => error ? reject(error) : resolve())));

  const address = server.address();
  const baseUrl = `http://127.0.0.1:${address.port}`;

  const page = await fetch(baseUrl);
  assert.equal(page.status, 200);
  assert.match(page.headers.get('content-type'), /text\/html/);
  const html = await page.text();
  assert.match(html, /TeamPulse/);
  assert.match(html, /<label for="team-filter">Filter by team<\/label>/);
  assert.match(html, /<select id="team-filter" name="team-filter">[\s\S]*?<option>All teams<\/option>[\s\S]*?<option>Support<\/option>/);

  const moduleResponse = await fetch(`${baseUrl}/src/tasks.js`);
  assert.equal(moduleResponse.status, 200);
  assert.match(await moduleResponse.text(), /export function addTask/);
});

test('static server returns 404 for missing files', async (t) => {
  const server = createAppServer();
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise((resolve, reject) => server.close((error) => error ? reject(error) : resolve())));

  const response = await fetch(`http://127.0.0.1:${server.address().port}/missing.js`);
  assert.equal(response.status, 404);
});

test('static server rejects unsupported methods', async (t) => {
  const server = createAppServer();
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise((resolve, reject) => server.close((error) => error ? reject(error) : resolve())));

  const response = await fetch(`http://127.0.0.1:${server.address().port}/`, { method: 'POST' });
  assert.equal(response.status, 405);
  assert.equal(response.headers.get('allow'), 'GET, HEAD');
});


test('static server blocks encoded path traversal outside the public directory', async (t) => {
  const server = createAppServer();
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise((resolve, reject) => server.close((error) => error ? reject(error) : resolve())));

  const response = await fetch(`http://127.0.0.1:${server.address().port}/%2e%2e%2fpackage.json`);
  assert.equal(response.status, 403);
  assert.doesNotMatch(await response.text(), /teampulse-agent-onboarding/);
});

test('static server supports HEAD without returning a response body', async (t) => {
  const server = createAppServer();
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise((resolve, reject) => server.close((error) => error ? reject(error) : resolve())));

  const response = await fetch(`http://127.0.0.1:${server.address().port}/`, { method: 'HEAD' });
  assert.equal(response.status, 200);
  assert.match(response.headers.get('content-type'), /text\/html/);
  assert.equal(await response.text(), '');
});
