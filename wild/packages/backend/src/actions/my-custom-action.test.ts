import { createMyCustomAction } from './my-custom-action';
import fs from 'fs';
import os from 'os';
import path from 'path';

describe('my:custom:action', () => {
  let tmpDir: string;
  const mockLogger = {
    info: jest.fn(),
    warn: jest.fn(),
    error: jest.fn(),
    debug: jest.fn(),
  };

  beforeEach(async () => {
    tmpDir = await fs.promises.mkdtemp(path.join(os.tmpdir(), 'scaffolder-test-'));
    jest.clearAllMocks();
  });

  afterEach(async () => {
    await fs.promises.rm(tmpDir, { recursive: true, force: true });
  });

  it('should have the exact action id my:custom:action', () => {
    const action = createMyCustomAction();
    expect(action.id).toBe('my:custom:action');
  });

  it('should create a file in the workspace with default content', async () => {
    const action = createMyCustomAction();
    const filename = 'test-output.txt';

    await action.handler({
      input: { filename },
      workspacePath: tmpDir,
      logger: mockLogger as any,
      logStream: {} as any,
      output: jest.fn(),
      createTemporaryDirectory: jest.fn(),
      checkpoint: jest.fn(),
      getInitiatorCredentials: jest.fn(),
      secrets: {},
    });

    const createdFilePath = path.join(tmpDir, filename);
    expect(fs.existsSync(createdFilePath)).toBe(true);
    const content = await fs.promises.readFile(createdFilePath, 'utf8');
    expect(content).toBe('File created by my:custom:action');
  });

  it('should create a file in the workspace with custom content and nested directories', async () => {
    const action = createMyCustomAction();
    const filename = 'nested/dir/custom-file.json';
    const customContent = JSON.stringify({ status: 'ok', generatedBy: 'Backstage Scaffolder' });

    await action.handler({
      input: { filename, content: customContent },
      workspacePath: tmpDir,
      logger: mockLogger as any,
      logStream: {} as any,
      output: jest.fn(),
      createTemporaryDirectory: jest.fn(),
      checkpoint: jest.fn(),
      getInitiatorCredentials: jest.fn(),
      secrets: {},
    });

    const createdFilePath = path.join(tmpDir, filename);
    expect(fs.existsSync(createdFilePath)).toBe(true);
    const content = await fs.promises.readFile(createdFilePath, 'utf8');
    expect(content).toBe(customContent);
  });
});
