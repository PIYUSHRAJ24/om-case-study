import { createTemplateAction } from '@backstage/plugin-scaffolder-node';
import fs from 'fs';
import path from 'path';

/**
 * Creates the 'my:custom:action' Scaffolder action that creates a file
 * in the temporary workspace.
 */
export function createMyCustomAction() {
  return createTemplateAction({
    id: 'my:custom:action',
    description: 'Creates a new file in the scaffolder temporary workspace',
    schema: {
      input: {
        filename: z =>
          z.string({
            description: 'The name or relative path of the file to create in the workspace',
          }),
        content: z =>
          z.string({
            description: 'The text content to write into the file',
          }).optional(),
      },
    },
    async handler(ctx) {
      const filename = ctx.input.filename;
      const content = ctx.input.content ?? 'File created by my:custom:action';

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
