// Fundo do Google (public/js/mapa-google.js e /api/config) — rode com: node testes/mapa_google.test.js
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const G = require('../public/js/mapa-google.js');
const config = require('../api/config.js');
let falhas = 0;
function teste(nome, fn) { try { fn(); console.log('  OK  ' + nome); } catch (e) { falhas++; console.log('  FALHA ' + nome + ': ' + e.message); } }
function lerConfig(env) {
  const nomes = ['GOOGLE_MAPS_API_KEY', 'GEMINI_API_KEY', 'GOOGLE_API_KEY'], antes = {};
  nomes.forEach((n) => { antes[n] = process.env[n]; delete process.env[n]; });
  Object.assign(process.env, env);
  let texto = '';
  config({}, { setHeader() {}, status() { return { send(t) { texto = t; } }; } });
  nomes.forEach((n) => { if (antes[n] === undefined) delete process.env[n]; else process.env[n] = antes[n]; });
  return JSON.parse(texto.replace(/^window\.APP_CONFIG = /, '').replace(/;\s*$/, ''));
}

teste('config: sem a variável, não há Google; com ela, a chave vai para a página', () => {
  assert.strictEqual(lerConfig({}).googleMapsChave, undefined);
  assert.strictEqual(lerConfig({ GOOGLE_MAPS_API_KEY: ' abc ' }).googleMapsChave, 'abc');
});
teste('config: a chave secreta do Gemini nunca é entregue, mesmo repetida', () => {
  assert.strictEqual(lerConfig({ GOOGLE_MAPS_API_KEY: 'x', GEMINI_API_KEY: 'x' }).googleMapsChave, undefined);
  assert.strictEqual(lerConfig({ GOOGLE_MAPS_API_KEY: 'x', GOOGLE_API_KEY: 'x' }).googleMapsChave, undefined);
});
teste('sem a chave, o módulo fica desligado', () => assert.strictEqual(G.disponivel(), false));
teste('sessão: português do Brasil; satélite com ruas e nomes', () => {
  assert.deepStrictEqual(G._corpoSessao('ruas', false), { language: 'pt-BR', region: 'BR', mapType: 'roadmap' });
  const s = G._corpoSessao('satelite', true);
  assert.deepStrictEqual(s.layerTypes, ['layerRoadmap']);
  assert.ok(s.mapType === 'satellite' && s.highDpi && s.scale === 'scaleFactor2x');
});
teste('sessão guardada: vale só com a mesma chave e com folga de validade', () => {
  const s = { sessao: 's', chave: 'k', expira: '10000' };
  assert.ok(G._sessaoValida(s, 'k', 5000 * 1000));
  assert.ok(!G._sessaoValida(s, 'outra', 5000 * 1000));
  assert.ok(!G._sessaoValida(s, 'k', 9000 * 1000));
  assert.ok(!G._sessaoValida(null, 'k', 0));
});
teste('zoom máximo do lugar pelos retângulos do Google', () => {
  const r = [{ maxZoom: 16, north: 10, south: -40, east: 0, west: -80 }, { maxZoom: 20, north: -25, south: -26, east: -49, west: -50 }];
  assert.strictEqual(G._zoomNoPonto(r, -25.4, -49.3), 20);
  assert.strictEqual(G._zoomNoPonto(r, -20, -49.3), 16);
  assert.strictEqual(G._zoomNoPonto(r, 50, 50), null);
  assert.strictEqual(G._zoomNoPonto(undefined, 0, 0), null);
});
teste('crédito sempre com "Google Maps" e sem HTML de fora', () => {
  assert.ok(/Google Maps/.test(G._credito('')));
  assert.ok(!/<img/.test(G._credito('<img src=x>')));
});
teste('segurança (CSP) libera o Google para imagem e consulta', () => {
  const v = fs.readFileSync(path.join(__dirname, '..', 'vercel.json'), 'utf8');
  ['img-src', 'connect-src'].forEach((d) => assert.ok(new RegExp(d + '[^;]*https://tile\\.googleapis\\.com').test(v), d));
});
teste('o sw.js não guarda os quadros do Google', () => {
  assert.ok(!/googleapis/.test(fs.readFileSync(path.join(__dirname, '..', 'public', 'sw.js'), 'utf8')));
});

console.log(falhas ? '\n' + falhas + ' falha(s).' : '\nTudo certo.');
process.exit(falhas ? 1 : 0);
