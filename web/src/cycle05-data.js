import { currentCycle04, digest256, readBytes, verifiedReader } from './cycle04-data.js';

const hash = /^[a-f0-9]{64}$/;
const assets = /^(?:sao-marcos\.geojson|guadalupe\.geojson|guadalupe-2025\.json|climate\.json|orbital-display\.json|8087-delta-(?:ndvi|ndmi)-extended\.png)$/;
const required = ['sao-marcos.geojson','guadalupe.geojson','guadalupe-2025.json','climate.json','orbital-display.json'];

export function verifyCycle05(manifest, inventory) {
  if (manifest?.contract !== 'aqua5-product-v1' || !hash.test(inventory) || manifest.science_inventory_sha256 !== inventory ||
      !manifest.files || !required.every(name => Object.hasOwn(manifest.files, name)) || Object.entries(manifest.files).some(([name, record]) =>
        !assets.test(name) || !record || !hash.test(record.sha256) || !Number.isSafeInteger(record.bytes) || record.bytes < 1)) {
    throw new Error('O inventário de apresentação diverge da edição científica.');
  }
  return manifest;
}

let current;
export function currentCycle05() {
  current ??= (async () => {
    const base = new URL('./lab/cycle05/', document.baseURI);
    const [science, bytes] = await Promise.all([currentCycle04(), readBytes(new URL('manifest.json', base), 'do Ciclo 05')]);
    const manifest = verifyCycle05(JSON.parse(new TextDecoder('utf-8', {fatal:true}).decode(bytes)), science.inventory);
    return {science, manifest, inventory:await digest256(bytes), ...verifiedReader(base, manifest.files, 'do Ciclo 05')};
  })().catch(error => { current = undefined; throw error; });
  return current;
}
