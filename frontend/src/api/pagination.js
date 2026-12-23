export function extractResults(data) {
  return Array.isArray(data) ? data : (data?.results || [])
}

export async function fetchAllPages(fetcher, params = {}, { pageSize = 200, maxPages = 20 } = {}) {
  const items = []
  let page = 1
  while (page <= maxPages) {
    const res = await fetcher({ ...params, page, page_size: pageSize })
    const data = res?.data
    if (Array.isArray(data)) return data
    items.push(...(data?.results || []))
    if (!data?.next) break
    page += 1
  }
  return items
}
