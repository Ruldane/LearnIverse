// Import rules of docs/architecture/dependency-rules.md. The two files change together.
// Order of the layers: app, routes, features, then design, shared and locales.

const above = (name, layer, targets) => ({
  name,
  severity: 'error',
  from: { path: `^src/${layer}/` },
  to: { path: `^src/(${targets})/` },
})

/** @type {import('dependency-cruiser').IConfiguration} */
export default {
  forbidden: [
    { name: 'no-cycle', severity: 'error', from: {}, to: { circular: true } },
    { name: 'must-resolve', severity: 'error', from: {}, to: { couldNotResolve: true } },
    {
      name: 'feature-through-its-public-file',
      comment: 'A feature is reached through src/features/<name>/public.ts only.',
      severity: 'error',
      from: { path: '^src/', pathNot: '^src/features/' },
      to: { path: '^src/features/', pathNot: '^src/features/[^/]+/public[.]ts$' },
    },
    {
      name: 'other-feature-through-its-public-file',
      severity: 'error',
      from: { path: '^src/features/([^/]+)/' },
      to: { path: '^src/features/', pathNot: '^src/features/($1/|[^/]+/public[.]ts$)' },
    },
    above('routes-below-app', 'routes', 'app'),
    above('features-below-routes', 'features', 'app|routes'),
    above('design-knows-no-business', 'design', 'app|routes|features|locales'),
    above('shared-knows-no-business', 'shared', 'app|routes|features|design'),
    above('locales-hold-texts-only', 'locales', 'app|routes|features|design|shared'),
    {
      name: 'no-provider-in-the-browser',
      severity: 'error',
      from: {},
      to: { path: '(@anthropic-ai|openai|deepagents)' },
    },
  ],
  options: {
    doNotFollow: { path: 'node_modules' },
    tsConfig: { fileName: 'tsconfig.json' },
    tsPreCompilationDeps: true,
  },
}
