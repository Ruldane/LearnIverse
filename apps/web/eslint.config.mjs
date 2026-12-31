import hooks from 'eslint-plugin-react-hooks'
import tseslint from 'typescript-eslint'

export default tseslint.config(
  { ignores: ['dist', 'tests/boundaries/forbidden'] },
  ...tseslint.configs.strict,
  hooks.configs.flat.recommended,
  { rules: { 'max-lines-per-function': ['error', { max: 80 }] } },
)
