// node steel_frame/test_engine.js — contrasta el motor con fórmulas cerradas
const SF = require('./engine.js'), assert = require('assert');
const near = (a, b, tol = 1e-3) => assert(Math.abs(a - b) <= tol * Math.abs(b), `${a} vs ${b}`);
let p = { type: 'U', H: 100, B: 50.5, C: 0, t: 1, id: 'u' }, g = SF.gross(p), m = SF.geom(p);
near(g.ysc, -3 * m.b ** 2 / (m.h + 6 * m.b));               // centro de cortantes U
p = { type: 'C', H: 200, B: 50, C: 15, t: 1.5, id: 'c' }; g = SF.gross(p); m = SF.geom(p);
const a = m.h, b = m.b, c = m.c, t = m.t;
near(-g.ysc, b * (3 * a * a * b + c * (6 * a * a - 8 * c * c)) / (a ** 3 + 6 * a * a * b + c * (8 * c * c - 12 * a * c + 6 * a * a)));
near(g.Iw, t * a * a * b * b / 12 * (2 * a ** 3 * b + 3 * a * a * b * b + 48 * c ** 4 + 112 * b * c ** 3 + 8 * a * c ** 3 + 48 * a * b * c * c + 12 * a * a * c * c + 12 * a * a * b * c + 6 * a ** 3 * c) / (6 * a * a * b + (a + 2 * c) ** 3 - 24 * a * c * c));
near(g.A, t * (a + 2 * b + 2 * c));
console.log('OK');
