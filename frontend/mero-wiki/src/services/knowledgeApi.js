import { API_URL } from "../config/api";

const KNOWLEDGE_API = `${API_URL}/knowledge`;

async function request(path, { signal } = {}) {
  const response = await fetch(`${KNOWLEDGE_API}${path}`, {
    headers: { Accept: "application/json" },
    signal,
  });
  if (!response.ok) {
    throw new Error(`Knowledge API request failed (${response.status})`);
  }
  return response.json();
}

export function getKnowledgeArticles(params = {}, options = {}) {
  const query = new URLSearchParams();

  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      query.set(key, value);
    }
  });

  const suffix = query.size ? `/?${query.toString()}` : "/";
  return request(suffix, options);
}

export function getKnowledgeArticle(slug, options = {}) {
  return request(`/${encodeURIComponent(slug)}/`, options);
}

export function getKnowledgeCategories(options = {}) {
  return request("/categories/", options);
}
