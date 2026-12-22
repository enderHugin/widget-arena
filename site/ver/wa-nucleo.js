// wa-nucleo.js
// Lo que necesita la pagina "Mis widgets" para hablar con Widget Arena: el codigo del grupo, el cifrado (BLAKE2b, como en el programa),
// los mensajes (JSON comprimido + cuerpo), MQTT por WebSocket, scrypt (para el codigo corto de enlazar) y un generador de QR.
// Sin dependencias: todo va aqui. En el navegador queda en window.WA; en Node (pruebas), en globalThis.WA.
(function (root) {
  'use strict';
  const te = new TextEncoder(), td = new TextDecoder();

  // ---------------------------------------------------------------- BLAKE2b (RFC 7693), con clave, longitud y "person"
  const IV32 = new Uint32Array([0xF3BCC908, 0x6A09E667, 0x84CAA73B, 0xBB67AE85, 0xFE94F82B, 0x3C6EF372, 0x5F1D36F1, 0xA54FF53A,
    0xADE682D1, 0x510E527F, 0x2B3E6C1F, 0x9B05688C, 0xFB41BD6B, 0x1F83D9AB, 0x137E2179, 0x5BE0CD19]);
  const SIGMA = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 14, 10, 4, 8, 9, 15, 13, 6, 1, 12, 0, 2, 11, 7, 5, 3,
    11, 8, 12, 0, 5, 2, 15, 13, 10, 14, 3, 6, 7, 1, 9, 4, 7, 9, 3, 1, 13, 12, 11, 14, 2, 6, 5, 10, 4, 0, 15, 8,
    9, 0, 5, 7, 2, 4, 10, 15, 14, 1, 11, 12, 6, 8, 3, 13, 2, 12, 6, 10, 0, 11, 8, 3, 4, 13, 7, 5, 15, 14, 1, 9,
    12, 5, 1, 15, 14, 13, 4, 10, 0, 7, 6, 3, 9, 2, 8, 11, 13, 11, 7, 14, 12, 1, 3, 9, 5, 0, 15, 4, 8, 6, 2, 10,
    6, 15, 14, 9, 11, 3, 0, 8, 12, 2, 13, 7, 1, 4, 10, 5, 10, 2, 8, 4, 7, 6, 1, 5, 15, 11, 9, 14, 3, 12, 13, 0,
    0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 14, 10, 4, 8, 9, 15, 13, 6, 1, 12, 0, 2, 11, 7, 5, 3].map(x => x * 2);
  const v = new Uint32Array(32), m = new Uint32Array(32);

  function add64aa(a, b) {
    const o0 = v[a] + v[b];
    let o1 = v[a + 1] + v[b + 1];
    if (o0 >= 0x100000000) o1++;
    v[a] = o0; v[a + 1] = o1;
  }
  function add64ac(a, b0, b1) {
    const o0 = v[a] + b0;
    let o1 = v[a + 1] + b1;
    if (o0 >= 0x100000000) o1++;
    v[a] = o0; v[a + 1] = o1;
  }
  function get32(arr, i) { return (arr[i] ^ (arr[i + 1] << 8) ^ (arr[i + 2] << 16) ^ (arr[i + 3] << 24)) >>> 0; }
  function G(a, b, c, d, ix, iy) {
    const x0 = m[ix], x1 = m[ix + 1], y0 = m[iy], y1 = m[iy + 1];
    add64aa(a, b); add64ac(a, x0, x1);
    let p = v[d] ^ v[a], q = v[d + 1] ^ v[a + 1];
    v[d] = q; v[d + 1] = p;
    add64aa(c, d);
    p = v[b] ^ v[c]; q = v[b + 1] ^ v[c + 1];
    v[b] = (p >>> 24) ^ (q << 8); v[b + 1] = (q >>> 24) ^ (p << 8);
    add64aa(a, b); add64ac(a, y0, y1);
    p = v[d] ^ v[a]; q = v[d + 1] ^ v[a + 1];
    v[d] = (p >>> 16) ^ (q << 16); v[d + 1] = (q >>> 16) ^ (p << 16);
    add64aa(c, d);
    p = v[b] ^ v[c]; q = v[b + 1] ^ v[c + 1];
    v[b] = (q >>> 31) ^ (p << 1); v[b + 1] = (p >>> 31) ^ (q << 1);
  }
  function compress(ctx, last) {
    for (let i = 0; i < 16; i++) { v[i] = ctx.h[i]; v[i + 16] = IV32[i]; }
    v[24] ^= ctx.t; v[25] ^= (ctx.t / 0x100000000);
    if (last) { v[28] = ~v[28]; v[29] = ~v[29]; }
    for (let i = 0; i < 32; i++) m[i] = get32(ctx.b, 4 * i);
    for (let i = 0; i < 12; i++) {
      const s = i * 16;
      G(0, 8, 16, 24, SIGMA[s], SIGMA[s + 1]); G(2, 10, 18, 26, SIGMA[s + 2], SIGMA[s + 3]);
      G(4, 12, 20, 28, SIGMA[s + 4], SIGMA[s + 5]); G(6, 14, 22, 30, SIGMA[s + 6], SIGMA[s + 7]);
      G(0, 10, 20, 30, SIGMA[s + 8], SIGMA[s + 9]); G(2, 12, 22, 24, SIGMA[s + 10], SIGMA[s + 11]);
      G(4, 14, 16, 26, SIGMA[s + 12], SIGMA[s + 13]); G(6, 8, 18, 28, SIGMA[s + 14], SIGMA[s + 15]);
    }
    for (let i = 0; i < 16; i++) ctx.h[i] = ctx.h[i] ^ v[i] ^ v[i + 16];
  }
  function b2bInit(outlen, key, person) {
    const ctx = { b: new Uint8Array(128), h: new Uint32Array(16), t: 0, c: 0, outlen };
    for (let i = 0; i < 16; i++) ctx.h[i] = IV32[i];
    const kl = key ? key.length : 0;
    ctx.h[0] ^= 0x01010000 ^ (kl << 8) ^ outlen;
    if (person) {
      const p = new Uint8Array(16); p.set(person.subarray(0, 16));
      ctx.h[12] ^= get32(p, 0); ctx.h[13] ^= get32(p, 4); ctx.h[14] ^= get32(p, 8); ctx.h[15] ^= get32(p, 12);
    }
    if (kl) { b2bUpdate(ctx, key); ctx.c = 128; }
    return ctx;
  }
  function b2bUpdate(ctx, input) {
    for (let i = 0; i < input.length; i++) {
      if (ctx.c === 128) { ctx.t += ctx.c; compress(ctx, false); ctx.c = 0; }
      ctx.b[ctx.c++] = input[i];
    }
  }
  function b2bFinal(ctx) {
    ctx.t += ctx.c;
    while (ctx.c < 128) ctx.b[ctx.c++] = 0;
    compress(ctx, true);
    const out = new Uint8Array(ctx.outlen);
    for (let i = 0; i < ctx.outlen; i++) out[i] = ctx.h[i >> 2] >> (8 * (i & 3));
    return out;
  }
  // blake2b(datos o [datos...], {n, key, person})
  function blake2b(partes, o) {
    o = o || {};
    const ctx = b2bInit(o.n || 64, o.key || null, o.person ? (typeof o.person === 'string' ? te.encode(o.person) : o.person) : null);
    for (const p of (Array.isArray(partes) ? partes : [partes])) b2bUpdate(ctx, typeof p === 'string' ? te.encode(p) : p);
    return b2bFinal(ctx);
  }
  const hex = b => Array.from(b, x => x.toString(16).padStart(2, '0')).join('');

  // ---------------------------------------------------------------- el codigo del grupo
  const ALF = '0123456789ABCDEFGHJKMNPQRSTVWXYZ';
  const control = body => ALF[Array.from(body).reduce((s, c, i) => s + (i + 1) * ALF.indexOf(c), 0) % 31];
  function codigoForma(texto) {
    let s = Array.from(String(texto || '').toUpperCase()).filter(ch => /[A-Z0-9]/.test(ch)).join('');
    if (s.startsWith('WA') && s.length === 22) s = s.slice(2);
    s = s.replace(/O/g, '0').replace(/[IL]/g, '1');
    if (s.length !== 20 || Array.from(s).some(ch => ALF.indexOf(ch) < 0) || control(s.slice(0, 19)) !== s[19]) return null;
    return s;
  }
  const codigoBonito = c => 'WA-' + c.match(/.{1,4}/g).join('-');
  function claves(codigo) {
    const base = blake2b(te.encode('wa-disp/' + codigo), { n: 64, person: 'wa-disp-grupo' });
    return { grupo: hex(blake2b(base, { n: 10, person: 'wa-disp-id' })),
      cif: blake2b(base, { n: 32, person: 'wa-disp-cif' }), mac: blake2b(base, { n: 32, person: 'wa-disp-mac' }) };
  }

  // ---------------------------------------------------------------- cifrar: flujo BLAKE2b con clave + etiqueta BLAKE2b (cubre el tema)
  function xorFlujo(data, clave, nonce) {
    const out = new Uint8Array(data.length), blk = new Uint8Array(nonce.length + 8);
    blk.set(nonce);
    for (let i = 0, n = 0; i < data.length; i += 64, n++) {
      let x = n;
      for (let k = 0; k < 8; k++) { blk[nonce.length + k] = x & 255; x = Math.floor(x / 256); }
      const ks = blake2b(blk, { n: 64, key: clave });
      const lim = Math.min(64, data.length - i);
      for (let j = 0; j < lim; j++) out[i + j] = data[i + j] ^ ks[j];
    }
    return out;
  }
  function etiqueta(k, nonce, aad, ct) {
    const l = new Uint8Array(4); new DataView(l.buffer).setUint32(0, aad.length, true);
    return blake2b([nonce, l, aad, ct], { n: 16, key: k.mac, person: 'wa-disp-tag' });
  }
  function aleatorio(n) { const b = new Uint8Array(n); crypto.getRandomValues(b); return b; }
  function cifrar(k, data, tema) {
    const aad = te.encode(tema || ''), nonce = aleatorio(16), ct = xorFlujo(data, k.cif, nonce);
    const tag = etiqueta(k, nonce, aad, ct), out = new Uint8Array(2 + 16 + ct.length + 16);
    out[0] = 0x57; out[1] = 0x31; out.set(nonce, 2); out.set(ct, 18); out.set(tag, 18 + ct.length);
    return out;
  }
  function descifrar(k, blob, tema) {
    if (!blob || blob.length < 34 || blob[0] !== 0x57 || blob[1] !== 0x31) return null;
    const nonce = blob.subarray(2, 18), ct = blob.subarray(18, blob.length - 16), tag = blob.subarray(blob.length - 16);
    const t2 = etiqueta(k, nonce, te.encode(tema || ''), ct);
    let d = 0;
    for (let i = 0; i < 16; i++) d |= t2[i] ^ tag[i];
    return d ? null : xorFlujo(ct, k.cif, nonce);
  }

  // ---------------------------------------------------------------- mensajes: 4 bytes de largo + JSON (zlib) + cuerpo
  async function flujo(datos, tr) {
    const s = new Blob([datos]).stream().pipeThrough(tr);
    return new Uint8Array(await new Response(s).arrayBuffer());
  }
  async function empaquetar(obj, cuerpo) {
    const j = await flujo(te.encode(JSON.stringify(obj)), new CompressionStream('deflate'));
    cuerpo = cuerpo || new Uint8Array(0);
    const out = new Uint8Array(4 + j.length + cuerpo.length);
    new DataView(out.buffer).setUint32(0, j.length, false);
    out.set(j, 4); out.set(cuerpo, 4 + j.length);
    return out;
  }
  async function desempaquetar(data) {
    const n = new DataView(data.buffer, data.byteOffset, data.byteLength).getUint32(0, false);
    if (n <= 0 || n > data.length - 4) throw new Error('mensaje mal formado');
    const raw = await flujo(data.subarray(4, 4 + n), new DecompressionStream('deflate'));
    if (raw.length > 4 * 1024 * 1024) throw new Error('mensaje demasiado grande');
    return [JSON.parse(td.decode(raw)), data.subarray(4 + n)];
  }
  async function abrir(k, tema, datos) {
    const p = descifrar(k, datos, tema);
    if (!p) return null;
    try { return await desempaquetar(p); } catch (e) { return null; }
  }
  async function cerrar(k, tema, obj, cuerpo) { return cifrar(k, await empaquetar(obj, cuerpo), tema); }

  // ---------------------------------------------------------------- MQTT 3.1.1 por WebSocket (QoS 0, retenidos)
  function mqStr(s) { const b = te.encode(s), o = new Uint8Array(2 + b.length); o[0] = b.length >> 8; o[1] = b.length & 255; o.set(b, 2); return o; }
  function mqLen(n) { const o = []; do { let d = n % 128; n = Math.floor(n / 128); if (n) d |= 128; o.push(d); } while (n); return o; }
  function mqPaquete(tipo, partes) {
    const n = partes.reduce((s, p) => s + p.length, 0), l = mqLen(n), out = new Uint8Array(1 + l.length + n);
    out[0] = tipo; out.set(l, 1);
    let o = 1 + l.length;
    for (const p of partes) { out.set(p, o); o += p.length; }
    return out;
  }
  class Mqtt {
    constructor(url, onMsg, onEstado) {
      this.url = url; this.onMsg = onMsg; this.onEstado = onEstado || (() => {});
      this.subs = new Set(); this.ws = null; this.buf = new Uint8Array(0); this.conectado = false; this.pid = 1;
      this.espera = 1000; this.parado = false; this.cid = 'waweb-' + hex(aleatorio(6));
    }
    start() { this.parado = false; this._abrir(); }
    stop() { this.parado = true; clearInterval(this._ping); try { this.ws && this.ws.close(); } catch (e) {} }
    _abrir() {
      let ws;
      try { ws = new WebSocket(this.url, ['mqtt']); } catch (e) { this._otraVez(); return; }
      ws.binaryType = 'arraybuffer';
      this.ws = ws; this.buf = new Uint8Array(0);
      ws.onopen = () => {
        const cuerpo = [mqStr('MQTT'), new Uint8Array([4, 2, 0, 60]), mqStr(this.cid)];
        ws.send(mqPaquete(0x10, cuerpo));
      };
      ws.onmessage = ev => this._datos(new Uint8Array(ev.data));
      ws.onclose = () => {
        const era = this.conectado; this.conectado = false; clearInterval(this._ping);
        if (era) this.onEstado(false);
        if (!this.parado) this._otraVez();
      };
      ws.onerror = () => {};
    }
    _otraVez() { setTimeout(() => { if (!this.parado) this._abrir(); }, this.espera); this.espera = Math.min(30000, this.espera * 2); }
    _datos(d) {
      const b = new Uint8Array(this.buf.length + d.length); b.set(this.buf); b.set(d, this.buf.length); this.buf = b;
      for (;;) {
        if (this.buf.length < 2) return;
        let n = 0, mul = 1, i = 1, ok = false;
        while (i < this.buf.length && i < 5) { const c = this.buf[i++]; n += (c & 127) * mul; mul *= 128; if (!(c & 128)) { ok = true; break; } }
        if (!ok || this.buf.length < i + n) return;
        const tipo = this.buf[0], cuerpo = this.buf.slice(i, i + n);
        this.buf = this.buf.slice(i + n);
        this._paquete(tipo, cuerpo);
      }
    }
    _paquete(tipo, c) {
      const t = tipo >> 4;
      if (t === 2) {                                       // CONNACK
        if (c[1] !== 0) { this.onEstado(false, 'rechazado ' + c[1]); this.ws.close(); return; }
        this.conectado = true; this.espera = 1000;
        clearInterval(this._ping); this._ping = setInterval(() => this._mandar(new Uint8Array([0xC0, 0])), 30000);
        if (this.subs.size) this._sub([...this.subs]);
        this.onEstado(true);
      } else if (t === 3) {                                // PUBLISH
        const qos = (tipo >> 1) & 3, tl = (c[0] << 8) | c[1], tema = td.decode(c.subarray(2, 2 + tl));
        let o = 2 + tl;
        if (qos) o += 2;
        try { this.onMsg(tema, c.subarray(o), !!(tipo & 1)); } catch (e) { console.error(e); }
      }
    }
    _mandar(p) { if (this.ws && this.ws.readyState === 1) { this.ws.send(p); return true; } return false; }
    _sub(temas) {
      const id = this.pid = (this.pid % 65535) + 1, partes = [new Uint8Array([id >> 8, id & 255])];
      for (const t of temas) { partes.push(mqStr(t)); partes.push(new Uint8Array([0])); }
      this._mandar(mqPaquete(0x82, partes));
    }
    subscribe(temas) { temas.forEach(t => this.subs.add(t)); if (this.conectado) this._sub(temas); }
    unsubscribe(temas) {
      temas.forEach(t => this.subs.delete(t));
      if (!this.conectado) return;
      const id = this.pid = (this.pid % 65535) + 1, partes = [new Uint8Array([id >> 8, id & 255])];
      for (const t of temas) partes.push(mqStr(t));
      this._mandar(mqPaquete(0xA2, partes));
    }
    publish(tema, datos, retenido) { return this._mandar(mqPaquete(0x30 | (retenido ? 1 : 0), [mqStr(tema), datos || new Uint8Array(0)])); }
  }

  // ---------------------------------------------------------------- scrypt (RFC 7914), para el codigo corto de enlazar
  async function pbkdf2(pass, salt, iter, len) {
    const k = await crypto.subtle.importKey('raw', pass, 'PBKDF2', false, ['deriveBits']);
    return new Uint8Array(await crypto.subtle.deriveBits({ name: 'PBKDF2', salt, iterations: iter, hash: 'SHA-256' }, k, len * 8));
  }
  function salsa8(B, x) {
    for (let i = 0; i < 16; i++) x[i] = B[i];
    const R = (a, b) => (a << b) | (a >>> (32 - b));
    for (let i = 0; i < 8; i += 2) {
      x[4] ^= R(x[0] + x[12], 7); x[8] ^= R(x[4] + x[0], 9); x[12] ^= R(x[8] + x[4], 13); x[0] ^= R(x[12] + x[8], 18);
      x[9] ^= R(x[5] + x[1], 7); x[13] ^= R(x[9] + x[5], 9); x[1] ^= R(x[13] + x[9], 13); x[5] ^= R(x[1] + x[13], 18);
      x[14] ^= R(x[10] + x[6], 7); x[2] ^= R(x[14] + x[10], 9); x[6] ^= R(x[2] + x[14], 13); x[10] ^= R(x[6] + x[2], 18);
      x[3] ^= R(x[15] + x[11], 7); x[7] ^= R(x[3] + x[15], 9); x[11] ^= R(x[7] + x[3], 13); x[15] ^= R(x[11] + x[7], 18);
      x[1] ^= R(x[0] + x[3], 7); x[2] ^= R(x[1] + x[0], 9); x[3] ^= R(x[2] + x[1], 13); x[0] ^= R(x[3] + x[2], 18);
      x[6] ^= R(x[5] + x[4], 7); x[7] ^= R(x[6] + x[5], 9); x[4] ^= R(x[7] + x[6], 13); x[5] ^= R(x[4] + x[7], 18);
      x[11] ^= R(x[10] + x[9], 7); x[8] ^= R(x[11] + x[10], 9); x[9] ^= R(x[8] + x[11], 13); x[10] ^= R(x[9] + x[8], 18);
      x[12] ^= R(x[15] + x[14], 7); x[13] ^= R(x[12] + x[15], 9); x[14] ^= R(x[13] + x[12], 13); x[15] ^= R(x[14] + x[13], 18);
    }
    for (let i = 0; i < 16; i++) B[i] = (B[i] + x[i]) >>> 0;
  }
  function blockMix(B, Y, r, x) {
    const X = B.slice(32 * r - 16, 32 * r), T = new Uint32Array(16);
    for (let i = 0; i < 2 * r; i++) {
      for (let j = 0; j < 16; j++) T[j] = X[j] ^ B[16 * i + j];
      salsa8(T, x);
      X.set(T);
      Y.set(T, (i % 2 ? r * 16 : 0) + (i >> 1) * 16);
    }
    B.set(Y);
  }
  async function scrypt(pass, salt, N, r, p, len) {
    const B8 = await pbkdf2(pass, salt, 1, 128 * r * p), out = new Uint8Array(B8.length);
    const W = 32 * r, V = new Uint32Array(W * N), Y = new Uint32Array(W), x = new Uint32Array(16);
    for (let k = 0; k < p; k++) {
      const X = new Uint32Array(W), dv = new DataView(B8.buffer, k * 128 * r, 128 * r);
      for (let i = 0; i < W; i++) X[i] = dv.getUint32(4 * i, true);
      for (let i = 0; i < N; i++) { V.set(X, i * W); blockMix(X, Y, r, x); }
      for (let i = 0; i < N; i++) {
        const j = X[W - 16] & (N - 1);
        for (let q = 0; q < W; q++) X[q] ^= V[j * W + q];
        blockMix(X, Y, r, x);
        if (i % 2048 === 2047) await new Promise(res => setTimeout(res, 0));          // no congelar la pagina
      }
      const dv2 = new DataView(out.buffer, k * 128 * r, 128 * r);
      for (let i = 0; i < W; i++) dv2.setUint32(4 * i, X[i], true);
    }
    return pbkdf2(pass, out, 1, len);
  }
  async function citaClaves(c) {
    const base = await scrypt(te.encode(c), te.encode('wa-cita-v1'), 16384, 8, 1, 64);
    return { tema: 'wa/v1/cita/' + hex(blake2b(base, { n: 10, person: 'wa-cita-tema' })),
      cif: blake2b(base, { n: 32, person: 'wa-cita-cif' }), mac: blake2b(base, { n: 32, person: 'wa-cita-mac' }) };
  }
  const citaNueva = () => Array.from(aleatorio(8), b => ALF[b & 31]).join('');

  // ---------------------------------------------------------------- QR (modo byte, correccion M), para "abrir en otro movil"
  const QR = (function () {
    const EXP = new Uint8Array(512), LOG = new Uint8Array(256);
    for (let i = 0, x = 1; i < 255; i++) { EXP[i] = x; LOG[x] = i; x <<= 1; if (x & 256) x ^= 0x11D; }
    for (let i = 255; i < 512; i++) EXP[i] = EXP[i - 255];
    const mul = (a, b) => (a && b) ? EXP[LOG[a] + LOG[b]] : 0;
    function rsDivisor(n) {
      let r = [1];
      for (let i = 0; i < n; i++) {
        const nr = new Array(r.length + 1).fill(0);
        for (let j = 0; j < r.length; j++) { nr[j] ^= r[j]; nr[j + 1] ^= mul(r[j], EXP[i]); }
        r = nr;
      }
      return r.slice(1);
    }
    function rsResto(data, div) {
      const res = new Array(div.length).fill(0);
      for (const b of data) {
        const f = b ^ res.shift(); res.push(0);
        for (let i = 0; i < div.length; i++) res[i] ^= mul(div[i], f);
      }
      return res;
    }
    // correccion M: [bloques, palabras de correccion por bloque] para versiones 1..10
    const ECC_M = [null, [1, 10], [1, 16], [1, 26], [2, 18], [2, 24], [4, 16], [4, 18], [4, 22], [5, 22], [5, 26]];
    const TOTAL = [null, 26, 44, 70, 100, 134, 172, 196, 242, 292, 346];
    const ALIGN = [null, [], [6, 18], [6, 22], [6, 26], [6, 30], [6, 34], [6, 22, 38], [6, 24, 42], [6, 26, 46], [6, 28, 50]];
    function generar(texto) {
      const datos = te.encode(texto);
      let ver = 1;
      for (; ver <= 10; ver++) {
        const [nb, ec] = ECC_M[ver], cap = TOTAL[ver] - nb * ec;
        if (4 + (ver < 10 ? 8 : 16) + datos.length * 8 <= cap * 8) break;
      }
      if (ver > 10) throw new Error('demasiado largo para el QR');
      const [nb, ec] = ECC_M[ver], ndata = TOTAL[ver] - nb * ec;
      const bits = [];
      const pon = (val, n) => { for (let i = n - 1; i >= 0; i--) bits.push((val >>> i) & 1); };
      pon(4, 4); pon(datos.length, ver < 10 ? 8 : 16);
      for (const b of datos) pon(b, 8);
      pon(0, Math.min(4, ndata * 8 - bits.length));
      while (bits.length % 8) bits.push(0);
      for (let pad = 0xEC; bits.length < ndata * 8; pad ^= 0xEC ^ 0x11) pon(pad, 8);
      const bytes = [];
      for (let i = 0; i < bits.length; i += 8) bytes.push(bits.slice(i, i + 8).reduce((a, b) => (a << 1) | b, 0));
      // bloques (cortos primero)
      const cortos = nb - (ndata % nb), lc = Math.floor(ndata / nb), div = rsDivisor(ec), bl = [], eb = [];
      for (let i = 0, o = 0; i < nb; i++) {
        const l = lc + (i < cortos ? 0 : 1), d = bytes.slice(o, o + l); o += l;
        bl.push(d); eb.push(rsResto(d, div));
      }
      const fin = [];
      for (let i = 0; i <= lc; i++) for (let j = 0; j < nb; j++) if (i < bl[j].length) fin.push(bl[j][i]);
      for (let i = 0; i < ec; i++) for (let j = 0; j < nb; j++) fin.push(eb[j][i]);
      const n = 17 + 4 * ver, mod = [], fun = [];
      for (let i = 0; i < n; i++) { mod.push(new Array(n).fill(false)); fun.push(new Array(n).fill(false)); }
      const set = (x, y, d) => { mod[y][x] = d; fun[y][x] = true; };
      for (let i = 0; i < n; i++) { set(6, i, i % 2 === 0); set(i, 6, i % 2 === 0); }
      const finder = (cx, cy) => {
        for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) {
          const x = cx + dx, y = cy + dy, d = Math.max(Math.abs(dx), Math.abs(dy));
          if (x >= 0 && x < n && y >= 0 && y < n) set(x, y, d !== 2 && d !== 4);
        }
      };
      finder(3, 3); finder(n - 4, 3); finder(3, n - 4);
      const al = ALIGN[ver];
      for (let i = 0; i < al.length; i++) for (let j = 0; j < al.length; j++) {
        if ((i === 0 && j === 0) || (i === 0 && j === al.length - 1) || (i === al.length - 1 && j === 0)) continue;
        for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) set(al[i] + dx, al[j] + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1);
      }
      const formato = (mask) => {
        let d = (0 << 3) | mask, rem = d;                      // M = 00
        for (let i = 0; i < 10; i++) rem = (rem << 1) ^ ((rem >>> 9) * 0x537);
        const b = ((d << 10) | rem) ^ 0x5412;
        for (let i = 0; i <= 5; i++) set(8, i, ((b >>> i) & 1) === 1);
        set(8, 7, ((b >>> 6) & 1) === 1); set(8, 8, ((b >>> 7) & 1) === 1); set(7, 8, ((b >>> 8) & 1) === 1);
        for (let i = 9; i < 15; i++) set(14 - i, 8, ((b >>> i) & 1) === 1);
        for (let i = 0; i < 8; i++) set(n - 1 - i, 8, ((b >>> i) & 1) === 1);
        for (let i = 8; i < 15; i++) set(8, n - 15 + i, ((b >>> i) & 1) === 1);
        set(8, n - 8, true);
      };
      formato(0);
      if (ver >= 7) {
        let rem = ver;
        for (let i = 0; i < 12; i++) rem = (rem << 1) ^ ((rem >>> 11) * 0x1F25);
        const b = (ver << 12) | rem;
        for (let i = 0; i < 18; i++) {
          const bit = ((b >>> i) & 1) === 1, a = n - 11 + (i % 3), c = Math.floor(i / 3);
          set(a, c, bit); set(c, a, bit);
        }
      }
      // datos en zigzag
      let i = 0;
      const tb = fin.length * 8;
      for (let right = n - 1; right >= 1; right -= 2) {
        if (right === 6) right = 5;
        for (let vert = 0; vert < n; vert++) for (let j = 0; j < 2; j++) {
          const x = right - j, up = ((right + 1) & 2) === 0, y = up ? n - 1 - vert : vert;
          if (!fun[y][x] && i < tb) { mod[y][x] = ((fin[i >>> 3] >>> (7 - (i & 7))) & 1) === 1; i++; }
        }
      }
      const enmascarar = (k) => {
        for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
          if (fun[y][x]) continue;
          let inv;
          switch (k) {
            case 0: inv = (x + y) % 2 === 0; break;
            case 1: inv = y % 2 === 0; break;
            case 2: inv = x % 3 === 0; break;
            case 3: inv = (x + y) % 3 === 0; break;
            case 4: inv = (Math.floor(x / 3) + Math.floor(y / 2)) % 2 === 0; break;
            case 5: inv = (x * y) % 2 + (x * y) % 3 === 0; break;
            case 6: inv = ((x * y) % 2 + (x * y) % 3) % 2 === 0; break;
            default: inv = ((x + y) % 2 + (x * y) % 3) % 2 === 0;
          }
          if (inv) mod[y][x] = !mod[y][x];
        }
      };
      const penal = () => {
        let p = 0;
        for (let pass = 0; pass < 2; pass++) for (let a = 0; a < n; a++) {
          let run = 1;
          for (let b = 1; b < n; b++) {
            const c0 = pass ? mod[b][a] : mod[a][b], c1 = pass ? mod[b - 1][a] : mod[a][b - 1];
            if (c0 === c1) { run++; if (run === 5) p += 3; else if (run > 5) p++; } else run = 1;
          }
        }
        for (let y = 0; y < n - 1; y++) for (let x = 0; x < n - 1; x++) {
          const c = mod[y][x];
          if (c === mod[y][x + 1] && c === mod[y + 1][x] && c === mod[y + 1][x + 1]) p += 3;
        }
        const pat = [true, false, true, true, true, false, true];
        for (let a = 0; a < n; a++) for (let b = 0; b + 10 < n; b++) for (const pass of [0, 1]) {
          const g = k => pass ? mod[b + k][a] : mod[a][b + k];
          let ok = true;
          for (let k = 0; k < 7; k++) if (g(k) !== pat[k]) { ok = false; break; }
          if (!ok) continue;
          const antes = [g(7), g(8), g(9), g(10)].every(z => !z);
          let antes2 = b >= 4;
          if (antes2) for (let k = 1; k <= 4; k++) if (pass ? mod[b - k][a] : mod[a][b - k]) { antes2 = false; break; }
          if (antes || antes2) p += 40;
        }
        let osc = 0;
        for (const row of mod) for (const c of row) if (c) osc++;
        p += Math.floor(Math.abs(osc * 20 - n * n * 10) / (n * n)) * 10;
        return p;
      };
      let mejor = 0, pm = Infinity;
      for (let k = 0; k < 8; k++) {
        enmascarar(k); formato(k);
        const pk = penal();
        if (pk < pm) { pm = pk; mejor = k; }
        enmascarar(k);
      }
      enmascarar(mejor); formato(mejor);
      return mod;
    }
    return { generar };
  })();

  root.WA = { blake2b, hex, te, td, ALF, control, codigoForma, codigoBonito, claves, cifrar, descifrar, xorFlujo,
    empaquetar, desempaquetar, abrir, cerrar, Mqtt, scrypt, citaClaves, citaNueva, aleatorio, QR };
})(typeof window !== 'undefined' ? window : globalThis);
