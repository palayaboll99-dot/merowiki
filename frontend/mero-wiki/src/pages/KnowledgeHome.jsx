import { useEffect, useState } from "react";
import KnowledgeCard from "../components/knowledge/KnowledgeCard";
import {
  getKnowledgeArticles,
  getKnowledgeCategories,
} from "../services/knowledgeApi";

function KnowledgeHome() {
  const [articles, setArticles] = useState([]);
  const [categories, setCategories] = useState([]);
  const [searchText, setSearchText] = useState("");
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [page, setPage] = useState(1);
  const [pagination, setPagination] = useState({ count: 0, next: null, previous: null });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const timer = window.setTimeout(() => setSearch(searchText.trim()), 250);
    return () => window.clearTimeout(timer);
  }, [searchText]);

  useEffect(() => {
    const controller = new AbortController();
    getKnowledgeCategories({ signal: controller.signal })
      .then(setCategories)
      .catch((requestError) => {
        if (requestError.name !== "AbortError" && requestError.code !== "ERR_CANCELED") {
          console.error("Unable to load knowledge categories:", requestError);
        }
      });

    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");

    getKnowledgeArticles({ search, category, page }, { signal: controller.signal })
      .then((data) => {
        setArticles(data.results);
        setPagination({
          count: data.count,
          next: data.next,
          previous: data.previous,
        });
      })
      .catch((requestError) => {
        if (requestError.name !== "AbortError" && requestError.code !== "ERR_CANCELED") {
          setError("Articles could not be loaded. Please try again.");
          console.error("Unable to load knowledge articles:", requestError);
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [search, category, page]);

  const updateCategory = (event) => {
    setCategory(event.target.value);
    setPage(1);
  };

  return (
    <main className="min-h-screen bg-gray-50">
      <div className="mx-auto max-w-7xl px-6 py-10 lg:px-8">
        <header>
          <p className="text-sm font-semibold uppercase tracking-wider text-blue-600">
            Mero Wiki
          </p>
          <h1 className="mt-2 text-3xl font-bold text-gray-900">Knowledge</h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-gray-500">
            Browse articles, guides, and useful information.
          </p>
        </header>

        <section
          aria-label="Search articles"
          className="mt-7 flex flex-col gap-3 sm:flex-row"
        >
          <label className="sr-only" htmlFor="knowledge-search">
            Search articles
          </label>
          <input
            id="knowledge-search"
            type="search"
            value={searchText}
            onChange={(event) => setSearchText(event.target.value)}
            placeholder="Search articles"
            className="min-h-11 flex-1 rounded-lg border border-gray-300 bg-white px-4 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
          />
          <label className="sr-only" htmlFor="knowledge-category">
            Filter by category
          </label>
          <select
            id="knowledge-category"
            value={category}
            onChange={updateCategory}
            className="min-h-11 rounded-lg border border-gray-300 bg-white px-4 text-sm text-gray-700 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
          >
            <option value="">All categories</option>
            {categories.map((item) => (
              <option key={item.slug} value={item.slug}>
                {item.name}
              </option>
            ))}
          </select>
        </section>

        {error && (
          <div
            role="alert"
            className="mt-8 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700"
          >
            {error}
          </div>
        )}

        {loading ? (
          <p className="mt-10 text-sm text-gray-500" role="status">
            Loading articles…
          </p>
        ) : !error && articles.length === 0 ? (
          <p className="mt-10 rounded-lg border border-gray-200 bg-white p-6 text-sm text-gray-600">
            No published articles match your search.
          </p>
        ) : (
          <>
            <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {articles.map((article) => (
                <KnowledgeCard key={article.slug} article={article} />
              ))}
            </div>
            <nav
              aria-label="Article pages"
              className="mt-8 flex items-center justify-between"
            >
              <p className="text-sm text-gray-500">
                {pagination.count} article{pagination.count === 1 ? "" : "s"}
              </p>
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={!pagination.previous}
                  onClick={() => setPage((current) => Math.max(1, current - 1))}
                  className="rounded-lg border border-gray-300 bg-white px-4 py-2 text-sm font-medium text-gray-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  Previous
                </button>
                <button
                  type="button"
                  disabled={!pagination.next}
                  onClick={() => setPage((current) => current + 1)}
                  className="rounded-lg border border-gray-300 bg-white px-4 py-2 text-sm font-medium text-gray-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  Next
                </button>
              </div>
            </nav>
          </>
        )}
      </div>
    </main>
  );
}

export default KnowledgeHome;
