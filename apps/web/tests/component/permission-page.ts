/** What an adult said yes to, as the server tells it. */
export const permission = (over: object = {}) => ({
  id: 'yes',
  document_id: 'a',
  reading_id: 'r',
  page: 0,
  text: 'Exercise 4.\nWhat is 1/8 of 24?',
  agreed_at: '2027-01-01T09:05:00Z',
  ended: null,
  ...over,
})
export const permissions = (...pages: object[]) => ({ recipient: 'anthropic', pages })
