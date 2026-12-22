import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const CLI_PATH = path.join(ROOT_DIR, 'bin', 'cli.js');

function runCli(args = []) {
  return spawnSync(process.execPath, [CLI_PATH, ...args], {
    cwd: ROOT_DIR,
    encoding: 'utf8',
    input: '',
    timeout: 5000
  });
}

describe('CLI bin/cli.js', () => {
  it('--help sai com código 0 e exibe instruções de uso', () => {
    const result = runCli(['--help']);
    assert.equal(result.status, 0);
    assert.match(result.stdout, /Uso: create-writerkit/);
    assert.match(result.stdout, /--version/);
    assert.match(result.stdout, /--target/);
  });

  it('-v e --version saem com código 0 e batem com package.json', () => {
    const pkg = JSON.parse(fs.readFileSync(path.join(ROOT_DIR, 'package.json'), 'utf8'));

    for (const flag of ['-v', '--version']) {
      const result = runCli([flag]);
      assert.equal(result.status, 0, `Flag ${flag} deve retornar código 0`);
      assert.equal(result.stdout.trim(), pkg.version);
    }
  });

  it('rejeita flag desconhecida com código 1', () => {
    const result = runCli(['--flag-inexistente']);
    assert.equal(result.status, 1);
    assert.match(result.stderr, /Opção desconhecida/i);
  });

  it('rejeita ausência de argumento com código 1', () => {
    const result = runCli([]);
    assert.equal(result.status, 1);
    assert.match(result.stderr, /forneça o nome da pasta/i);
  });

  it('rejeita nome de pasta inválido ".." com código 1', () => {
    const result = runCli(['..']);
    assert.equal(result.status, 1);
    assert.match(result.stderr, /Nome de pasta inválido/i);
  });

  it('rejeita nome de pasta inválido "foo/bar" com código 1', () => {
    const result = runCli(['foo/bar']);
    assert.equal(result.status, 1);
    assert.match(result.stderr, /Nome de pasta inválido/i);
  });
});

describe('Alinhamento entre memory.json e memory.schema.json', () => {
  it('skills/writerkit-init/memory/memory.json possui todos os campos obrigatórios de memory/memory.schema.json', () => {
    const memoryPath = path.join(ROOT_DIR, 'skills', 'writerkit-init', 'memory', 'memory.json');
    const schemaPath = path.join(ROOT_DIR, 'memory', 'memory.schema.json');

    const memory = JSON.parse(fs.readFileSync(memoryPath, 'utf8'));
    const schema = JSON.parse(fs.readFileSync(schemaPath, 'utf8'));

    function validateObjectAgainstSchema(obj, subSchema, pathLabel) {
      assert.equal(typeof obj, 'object', `${pathLabel} deve ser um objeto`);
      assert.notEqual(obj, null, `${pathLabel} não pode ser null`);

      for (const reqField of subSchema.required || []) {
        assert.ok(
          Object.prototype.hasOwnProperty.call(obj, reqField),
          `Campo obrigatório "${pathLabel}.${reqField}" ausente em memory.json`
        );
      }

      if (subSchema.additionalProperties === false && subSchema.properties) {
        const allowedKeys = new Set(Object.keys(subSchema.properties));
        for (const key of Object.keys(obj)) {
          assert.ok(
            allowedKeys.has(key),
            `Campo inesperado "${pathLabel}.${key}" não permitido pelo schema`
          );
        }
      }

      if (subSchema.properties) {
        for (const [key, propSchema] of Object.entries(subSchema.properties)) {
          if (!Object.prototype.hasOwnProperty.call(obj, key)) continue;
          const val = obj[key];
          if (propSchema.type === 'object') {
            validateObjectAgainstSchema(val, propSchema, `${pathLabel}.${key}`);
          } else if (propSchema.type === 'array') {
            assert.ok(Array.isArray(val), `${pathLabel}.${key} deve ser um array`);
          } else if (propSchema.type === 'string') {
            assert.equal(typeof val, 'string', `${pathLabel}.${key} deve ser string`);
          }
        }
      }
    }

    validateObjectAgainstSchema(memory, schema, 'memory');
  });
});
