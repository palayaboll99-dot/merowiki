import { API_URL } from "../config/api";
import apiClient from "../api/client";

async function request(path, { signal } = {}) {
  const apiOrigin = API_URL || window.location.origin;
  const response = await apiClient.get(`${apiOrigin}/knowledge${path}`, { signal });
  return response.data;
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
