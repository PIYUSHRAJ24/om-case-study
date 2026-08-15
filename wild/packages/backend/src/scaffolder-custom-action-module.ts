import { createBackendModule } from '@backstage/backend-plugin-api';
import { scaffolderActionsExtensionPoint } from '@backstage/plugin-scaffolder-node/alpha';
import { createMyCustomAction } from './actions/my-custom-action';

/**
 * Scaffolder backend module that registers the 'my:custom:action' action
 * into the Scaffolder plugin using the new Backstage backend system.
 */
export const scaffolderModuleCustomAction = createBackendModule({
  pluginId: 'scaffolder',
  moduleId: 'my-custom-action',
  register(env) {
    env.registerInit({
      deps: {
        scaffolder: scaffolderActionsExtensionPoint,
      },
      async init({ scaffolder }) {
        scaffolder.addActions(createMyCustomAction());
      },
    });
  },
});

export default scaffolderModuleCustomAction;
