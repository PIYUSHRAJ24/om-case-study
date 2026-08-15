import { createTemplateAction } from '@backstage/plugin-scaffolder-node';
import fs from 'fs';
import path from 'path';

/**
 * Creates the 'my:custom:action' Scaffolder action that creates a file
 * in the temporary workspace.
 */
export function createMyCustomAction() {
  return createTemplateAction<{
    filename: string;
    content?: string;
  }>({
    id: 'my:custom:action',
    description: 'Creates a new file in the scaffolder temporary workspace',
    schema: {
      input: {
        type: 'object',
        required: ['filename'],
        properties: {
          filename: {
            title: 'Filename',
            description: 'The name or relative path of the file to create in the workspace',
            type: 'string',
          },
          content: {
            title: 'File Content',
            description: 'The text content to write into the file',
            type: 'string',
          },
        },
      },
    },
    async handler(ctx) {
      const { filename, content = 'File created by my:custom:action' } = ctx.input;

      if (!filename || typeof filename !== 'string') {
        throw new Error('Filename input is required and must be a string');
      }

      // Secure path resolution within the workspace
      const targetPath = path.resolve(ctx.workspacePath, filename);
      if (!targetPath.startsWith(path.resolve(ctx.workspacePath))) {
        throw new Error(`Invalid filename path traversal attempt: ${filename}`);
      }

      // Ensure directory exists
      const targetDir = path.dirname(targetPath);
      await fs.promises.mkdir(targetDir, { recursive: true });

      // Write the file
      ctx.logger.info(`Creating file in workspace: ${filename}`);
      await fs.promises.writeFile(targetPath, content, 'utf8');
      ctx.logger.info(`Successfully created file: ${filename} (${content.length} bytes)`);
    },
  });
}
