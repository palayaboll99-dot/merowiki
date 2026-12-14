import { CalendarDays, ArrowRight } from "lucide-react";
import { Link } from "react-router-dom";

function KnowledgeCard({ article }) {
  const category = article.categories?.[0]?.name;
  const date = article.publication_date
    ? new Date(article.publication_date).toLocaleDateString()
    : null;

  return (
    <article className="group overflow-hidden rounded-2xl border border-gray-200 bg-white transition hover:-translate-y-1 hover:shadow-md">
      {article.featured_image?.url ? (
        <img
          src={article.featured_image.url}
          alt={article.featured_image.alt || ""}
          className="h-48 w-full object-cover"
          loading="lazy"
        />
      ) : (
        <div className="flex h-48 items-center justify-center bg-blue-50 text-4xl text-blue-600">
          MW
        </div>
      )}

      <div className="p-5">
        {category && (
          <span className="text-xs font-semibold text-blue-600">{category}</span>
        )}
        <h2 className="mt-2 line-clamp-2 text-lg font-semibold text-gray-900 group-hover:text-blue-600">
          {article.title}
        </h2>
        {article.subtitle && (
          <p className="mt-2 line-clamp-3 text-sm leading-6 text-gray-500">
            {article.subtitle}
          </p>
        )}
        {date && (
          <div className="mt-4 flex items-center gap-2 text-xs text-gray-400">
            <CalendarDays size={14} />
            <time dateTime={article.publication_date}>{date}</time>
          </div>
        )}
        <Link
          to={`/knowledge/${article.slug}`}
          className="mt-5 flex items-center gap-1 text-sm font-semibold text-blue-600 transition group-hover:gap-2"
        >
          Read article
          <ArrowRight size={16} />
        </Link>
      </div>
    </article>
  );
}

export default KnowledgeCard;
