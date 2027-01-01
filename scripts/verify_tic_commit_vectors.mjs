#!/usr/bin/env node
/**
 * TIC-RFC-0001 v1.2.1 Official Independent Node.js Cross-Verifier
 * Uses Node.js native OpenSSL Ed25519 + SHA-256 + native JS UTF-16 key sort
 * to independently verify docs/vectors/tic_rfc_0001_v1_2_1_vectors.json (TV-1..TV-7).
 */
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const vecPath = process.argv[2] || path.resolve(__dirname, '..', 'docs', 'vectors', 'tic_rfc_0001_v1_2_1_vectors.json');
const v = JSON.parse(fs.readFileSync(vecPath, 'utf8'));

function sha256Hex(bufOrStr) {
  return crypto.createHash('sha256').update(bufOrStr).digest('hex');
}
function sha256Raw(buf) {
  return crypto.createHash('sha256').update(buf).digest();
}
function pkcs8FromSeedHex(seedHex) {
  const der = Buffer.concat([Buffer.from('302e020100300506032b657004220420', 'hex'), Buffer.from(seedHex, 'hex')]);
  return crypto.createPrivateKey({ key: der, format: 'der', type: 'pkcs8' });
}
function spkiFromPubHex(pubHex) {
  const der = Buffer.concat([Buffer.from('302a300506032b6570032100', 'hex'), Buffer.from(pubHex, 'hex')]);
  return crypto.createPublicKey({ key: der, format: 'der', type: 'spki' });
}
function jcsDumps(obj) {
  if (obj === null) return 'null';
  if (typeof obj === 'boolean') return obj ? 'true' : 'false';
  if (typeof obj === 'number') {
    if (!Number.isSafeInteger(obj)) throw new Error(`Unsafe or float number: ${obj}`);
    return String(obj);
  }
  if (typeof obj === 'string') return JSON.stringify(obj);
  if (Array.isArray(obj)) return '[' + obj.map(jcsDumps).join(',') + ']';
  if (typeof obj === 'object') {
    // JS Array.prototype.sort() sorts strings strictly by UTF-16 code units (RFC 8785 Sec 3.2.3)
    const keys = Object.keys(obj).sort();
    return '{' + keys.map((k) => `${JSON.stringify(k)}:${jcsDumps(obj[k])}`).join(',') + '}';
  }
  throw new Error(`Unsupported type: ${typeof obj}`);
}
function hLeaf(buf) { return sha256Raw(Buffer.concat([Buffer.from([0x00]), buf])); }
function hNode(l, r) { return sha256Raw(Buffer.concat([Buffer.from([0x01]), l, r])); }
function verifyInclusion(leafHash, index, treeSize, proofHex, expectedRootHex) {
  let fn = index, sn = treeSize - 1, r = leafHash;
  for (const ph of proofHex) {
    if (sn === 0) return false;
    const p = Buffer.from(ph, 'hex');
    if ((fn & 1) === 1 || fn === sn) {
      r = hNode(p, r);
      while ((fn & 1) === 0 && fn !== 0) { fn >>= 1; sn >>= 1; }
    } else {
      r = hNode(r, p);
    }
    fn >>= 1; sn >>= 1;
  }
  return sn === 0 && r.toString('hex') === expectedRootHex;
}
function verifyConsistency(firstSize, secondSize, firstRootHex, secondRootHex, proofHex) {
  if (firstSize <= 0 || firstSize > secondSize) return false;
  if (firstSize === secondSize) return proofHex.length === 0 && firstRootHex === secondRootHex;
  const isPow2 = (firstSize & (firstSize - 1)) === 0;
  const nodes = (isPow2 ? [firstRootHex, ...proofHex] : [...proofHex]).map((h) => Buffer.from(h, 'hex'));
  let fn = firstSize - 1, sn = secondSize - 1;
  while ((fn & 1) === 1) { fn >>= 1; sn >>= 1; }
  let fr = nodes[0], sr = nodes[0];
  for (let i = 1; i < nodes.length; i++) {
    if (sn === 0) return false;
    const c = nodes[i];
    if ((fn & 1) === 1 || fn === sn) {
      fr = hNode(c, fr); sr = hNode(c, sr);
      while ((fn & 1) === 0 && fn !== 0) { fn >>= 1; sn >>= 1; }
    } else {
      sr = hNode(sr, c);
    }
    fn >>= 1; sn >>= 1;
  }
  return sn === 0 && fr.toString('hex') === firstRootHex && sr.toString('hex') === secondRootHex;
}
function assertEq(label, got, exp) {
  if (got !== exp) throw new Error(`MISMATCH ${label}:\n  got: ${got}\n  exp: ${exp}`);
}

const ids = v.identities;
const seatSeedHex = sha256Hex(`tic-seat-ed25519-v1:seed:${ids.seat_id}:${ids.test_seat_secret_hex}`);
assertEq('seat_seed', seatSeedHex, ids.seat_ed25519_seed_hex);
const seatPriv = pkcs8FromSeedHex(seatSeedHex);
const seatPubRaw = crypto.createPublicKey(seatPriv).export({ format: 'der', type: 'spki' }).subarray(12);
assertEq('seat_pubkey_hex', seatPubRaw.toString('hex'), ids.seat_pubkey_hex);
assertEq('seat_pubkey_b64', seatPubRaw.toString('base64'), ids.seat_pubkey_b64);

// P1-2 Legacy bind HMAC proof
const bindDigest = sha256Hex(`TIC-BIND-PUBKEY-V1.2.1:${ids.seat_pubkey_b64}`);
assertEq('legacy_bind_digest', bindDigest, ids.legacy_bind_digest_sha256);
const bindHmac = crypto.createHmac('sha256', Buffer.from(ids.test_seat_secret_hex, 'utf8'))
  .update(`tic-seat-v2:proof:${ids.seat_id}:${bindDigest}:${ids.legacy_bind_timestamp_utc}`)
  .digest('hex');
assertEq('legacy_bind_hmac', bindHmac, ids.legacy_bind_hmac_sha256);

const srvPriv = pkcs8FromSeedHex(ids.server_ed25519_seed_hex);
const srvPubRaw = crypto.createPublicKey(srvPriv).export({ format: 'der', type: 'spki' }).subarray(12);
assertEq('server_pubkey_hex', srvPubRaw.toString('hex'), ids.server_pubkey_hex);
assertEq('server_pubkey_b64', srvPubRaw.toString('base64'), ids.server_pubkey_b64);

const seatPubKey = spkiFromPubHex(ids.seat_pubkey_hex);
const srvPubKey = spkiFromPubHex(ids.server_pubkey_hex);

for (const name of ['tv1', 'tv2']) {
  const tv = v[name];
  assertEq(`${name}.content_sha256`, sha256Hex(Buffer.from(tv.content_text, 'utf8')), tv.content_sha256);
  assertEq(`${name}.commit_payload_jcs`, jcsDumps(tv.commit_payload), tv.commit_payload_jcs);
  assertEq(`${name}.payload_sha256`, sha256Hex(Buffer.from(tv.commit_payload_jcs, 'utf8')), tv.payload_sha256);
  assertEq(`${name}.salted_commitment`, sha256Hex(Buffer.from(`TIC-COMMIT-V1.2.1\n${tv.payload_sha256}\n${tv.salt_hex}`, 'utf8')), tv.salted_commitment_sha256);
  assertEq(`${name}.chain_obj_jcs`, jcsDumps(tv.chain_obj), tv.chain_obj_jcs);
  assertEq(`${name}.chain_hash`, sha256Hex(Buffer.from(tv.chain_obj_jcs, 'utf8')), tv.chain_hash);
  assertEq(`${name}.req_auth_jcs`, jcsDumps(tv.req_auth_payload), tv.req_auth_jcs);
  const reqMsg = Buffer.from(`TIC-REQ-V1.2.1\n${tv.req_auth_jcs}`, 'utf8');
  assertEq(`${name}.seat_sig_b64`, crypto.sign(null, reqMsg, seatPriv).toString('base64'), tv.seat_sig_b64);
  if (!crypto.verify(null, reqMsg, seatPubKey, Buffer.from(tv.seat_sig_b64, 'base64'))) throw new Error(`${name} sig verify failed`);
  assertEq(`${name}.leaf_jcs`, jcsDumps(tv.leaf_obj), tv.leaf_jcs);
  assertEq(`${name}.leaf_hash`, hLeaf(Buffer.from(tv.leaf_jcs, 'utf8')).toString('hex'), tv.leaf_hash_hex);
}

// TV-3
const leaf0 = Buffer.from(v.tv1.leaf_hash_hex, 'hex');
if (!verifyInclusion(leaf0, 0, 2, v.tv3.inclusion_leaf0_in_2, v.tv3.root_size_2)) throw new Error('tv3 inclusion failed');
if (!verifyConsistency(1, 2, v.tv3.root_size_1, v.tv3.root_size_2, v.tv3.consistency_1_to_2)) throw new Error('tv3 consistency failed');
assertEq('tv3.sth2_jcs', jcsDumps(v.tv3.sth2_payload), v.tv3.sth2_jcs);
const sthMsg = Buffer.from(`TIC-STH-V1.2.1\n${v.tv3.sth2_jcs}`, 'utf8');
assertEq('tv3.sth2_sig_b64', crypto.sign(null, sthMsg, srvPriv).toString('base64'), v.tv3.sth2_sig_b64);
if (!crypto.verify(null, sthMsg, srvPubKey, Buffer.from(v.tv3.sth2_sig_b64, 'base64'))) throw new Error('tv3 sth verify failed');

// TV-4
assertEq('tv4.jcs', jcsDumps(v.tv4.obj), v.tv4.jcs);
assertEq('tv4.sha256', sha256Hex(Buffer.from(v.tv4.jcs, 'utf8')), v.tv4.sha256);

// TV-5
const leaf3 = hLeaf(Buffer.from('TIC-TV5-LEAF-3', 'utf8'));
assertEq('tv5.leaf3', leaf3.toString('hex'), v.tv5.leaf3_hash);
if (!verifyInclusion(leaf3, 3, 5, v.tv5.inclusion_leaf3_in_5, v.tv5.root_size_5)) throw new Error('tv5 inclusion failed');
if (!verifyConsistency(2, 5, v.tv3.root_size_2, v.tv5.root_size_5, v.tv5.consistency_2_to_5)) throw new Error('tv5 consistency failed');

// TV-6
const powHex = sha256Hex(Buffer.from(`${v.tv6.input_prefix}${v.tv6.pow_nonce_u64}`, 'utf8'));
assertEq('tv6.pow_hash', powHex, v.tv6.pow_hash_hex);
if (!powHex.startsWith('0000')) throw new Error('tv6 pow < 16 zero bits');

// TV-7 Reveal auth signature
assertEq('tv7.reveal_auth_jcs', jcsDumps(v.tv7_reveal.reveal_auth_payload), v.tv7_reveal.reveal_auth_jcs);
const revMsg = Buffer.from(`TIC-REVEAL-V1.2.1\n${v.tv7_reveal.reveal_auth_jcs}`, 'utf8');
assertEq('tv7.seat_sig_b64', crypto.sign(null, revMsg, seatPriv).toString('base64'), v.tv7_reveal.seat_sig_b64);
if (!crypto.verify(null, revMsg, seatPubKey, Buffer.from(v.tv7_reveal.seat_sig_b64, 'base64'))) throw new Error('tv7 reveal verify failed');

console.log('NODE.JS NATIVE OPENSSL CROSS-VERIFICATION PASSED 100% (TV-1..TV-7 + LEGACY BIND HMAC)!');
