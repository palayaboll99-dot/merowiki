import { useEffect, useState } from "react";
import { ArrowLeft, CalendarDays } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import KnowledgeContent from "../components/knowledge/KnowledgeContent";
import KnowledgeInfoPanel from "../components/knowledge/KnowledgeInfoPanel";
import { getKnowledgeArticle } from "../services/knowledgeApi";

function KnowledgeArticle() {
  const { slug } = useParams();
  const [article, setArticle] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    setArticle(null);

    getKnowledgeArticle(slug, { signal: controller.signal })
      .then(setArticle)
      .catch((requestError) => {
        if (requestError.name !== "AbortError" && requestError.code !== "ERR_CANCELED") {
          setError(
            requestError.response?.status === 404
              ? "This article could not be found."
              : "The article could not be loaded. Please try again.",
          );
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [slug]);

  if (loading) {
    return (
      <main className="min-h-screen bg-gray-50 px-6 py-16">
        <p className="mx-auto max-w-4xl text-sm text-gray-500" role="status">
          Loading article…
        </p>
      </main>
    );
  }

  if (error || !article) {
    return (
      <main className="min-h-screen bg-gray-50 px-6 py-16">
        <div className="mx-auto max-w-3xl rounded-xl border border-gray-200 bg-white p-8 text-center">
          <h1 className="text-2xl font-bold text-gray-900">Article unavailable</h1>
          <p className="mt-2 text-sm text-gray-600">
            {error || "This article could not be found."}
          </p>
          <Link
            to="/knowledge"
            className="mt-6 inline-flex items-center gap-2 text-sm font-semibold text-blue-600"
          >
            <ArrowLeft size={16} />
            Back to Profile
          </Link>
        </div>
      </main>
    );
  }

  const category = article.categories?.[0]?.name;

  return (
    <main className="min-h-screen bg-gray-50">
      <div className="mx-auto max-w-7xl px-6 py-8 lg:px-8">
        <Link
          to="/knowledge"
          className="mb-6 inline-flex items-center gap-2 text-sm font-medium text-gray-600 hover:text-blue-600"
        >
          <ArrowLeft size={18} />
          Back to Profile
        </Link>

        <article className="rounded-2xl border border-gray-200 bg-white p-6 shadow-sm sm:p-10">
          <header className="border-b border-gray-100 pb-7">
            {category && (
              <span className="text-sm font-semibold text-blue-600">
                {category}
              </span>
            )}
            <h1 className="mt-2 text-3xl font-bold leading-tight text-gray-900 sm:text-4xl">
              {article.title}
            </h1>
            {article.subtitle && (
              <p className="mt-3 max-w-3xl text-lg leading-7 text-gray-600">
                {article.subtitle}
              </p>
            )}
            <div className="mt-4 flex flex-wrap items-center gap-4 text-sm text-gray-500">
              {article.publication_date && (
                <span className="inline-flex items-center gap-2">
                  <CalendarDays size={16} />
                  <time dateTime={article.publication_date}>
                    {new Date(article.publication_date).toLocaleDateString()}
                  </time>
                </span>
              )}
              {article.author?.name && <span>By {article.author.name}</span>}
            </div>
          </header>

          <div className="mt-8 grid gap-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
            <div className="min-w-0">
              {article.featured_image?.url && (
                <figure className="mb-8">
                  <img
                    src={article.featured_image.url}
                    alt={article.featured_image.alt || ""}
                    className="max-h-[34rem] w-full rounded-xl object-cover"
                  />
                  {article.image_caption && (
                    <figcaption className="mt-2 text-center text-sm text-gray-500">
                      {article.image_caption}
                    </figcaption>
                  )}
                </figure>
              )}
              <KnowledgeContent blocks={article.body} />

              {article.tags?.length > 0 && (
                <ul className="mt-8 flex flex-wrap gap-2 border-t border-gray-100 pt-5">
                  {article.tags.map((tag) => (
                    <li
                      key={tag.slug}
                      className="rounded-full bg-gray-100 px-3 py-1 text-xs text-gray-600"
                    >
                      {tag.name}
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <KnowledgeInfoPanel fields={article.information_panel} />
          </div>
        </article>
      </div>
    </main>
  );
}

export default KnowledgeArticle;
