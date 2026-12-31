import '@testing-library/jest-dom/vitest'
import { cleanup, configure } from '@testing-library/react'
import { afterEach } from 'vitest'

// One second, the default, is too short on a computer that builds images at the same time.
configure({ asyncUtilTimeout: 5_000 })

afterEach(cleanup)
