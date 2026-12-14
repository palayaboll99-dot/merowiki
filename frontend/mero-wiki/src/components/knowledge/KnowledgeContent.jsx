import DOMPurify from "dompurify";
import { Link } from "react-router-dom";

function RichText({ html }) {
  const cleanHtml = DOMPurify.sanitize(html || "");
  return <div dangerouslySetInnerHTML={{ __html: cleanHtml }} />;
}

function KnowledgeContent({ blocks = [] }) {
  return (
    <div className="knowledge-content space-y-7">
      {blocks.map((block, index) => {
        const key = `${block.type}-${index}`;

        if (block.type === "paragraph") {
          return <RichText key={key} html={block.value} />;
        }

        if (block.type === "heading") {
          const Heading = ["h2", "h3", "h4"].includes(block.value.level)
            ? block.value.level
            : "h2";
          return (
            <Heading key={key} className="font-bold text-gray-900">
              {block.value.text}
            </Heading>
          );
        }

        if (block.type === "list") {
          return (
            <ul key={key} className="list-disc space-y-2 pl-6">
              {block.value.map((item, itemIndex) => (
                <li key={`${key}-${itemIndex}`}>{item}</li>
              ))}
            </ul>
          );
        }

        if (block.type === "image") {
          return (
            <figure key={key}>
              <img
                src={block.value.url}
                alt={block.value.alt || ""}
                className="mx-auto max-h-[34rem] w-auto max-w-full rounded-xl object-contain"
                loading="lazy"
              />
              {block.value.caption && (
                <figcaption className="mt-2 text-center text-sm text-gray-500">
                  {block.value.caption}
                </figcaption>
              )}
            </figure>
          );
        }

        if (block.type === "quote") {
          return (
            <blockquote
              key={key}
              className="border-l-4 border-blue-500 pl-5 text-lg italic text-gray-700"
            >
              <RichText html={block.value.text} />
              {block.value.attribution && (
                <cite className="mt-2 block text-sm not-italic text-gray-500">
                  {block.value.attribution}
                </cite>
              )}
            </blockquote>
          );
        }

        if (block.type === "table") {
          return (
            <div key={key} className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-sm">
                {block.value.headers?.length > 0 && (
                  <thead>
                    <tr>
                      {block.value.headers.map((header, headerIndex) => (
                        <th
                          key={`${key}-header-${headerIndex}`}
                          className="border border-gray-200 bg-gray-50 px-3 py-2 font-semibold"
                        >
                          {header}
                        </th>
                      ))}
                    </tr>
                  </thead>
                )}
                <tbody>
                  {block.value.rows.map((row, rowIndex) => (
                    <tr key={`${key}-row-${rowIndex}`}>
                      {row.map((cell, cellIndex) => (
                        <td
                          key={`${key}-${rowIndex}-${cellIndex}`}
                          className="border border-gray-200 px-3 py-2"
                        >
                          {cell}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          );
        }

        if (block.type === "reference") {
          return (
            <div key={key} className="text-sm text-gray-600">
              <span className="font-semibold">{block.value.label}</span>
              {block.value.url && (
                <>
                  {": "}
                  <a
                    href={block.value.url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-blue-600 underline"
                  >
                    {block.value.url}
                  </a>
                </>
              )}
              {block.value.details && <RichText html={block.value.details} />}
            </div>
          );
        }

        if (block.type === "related_articles") {
          return (
            <section key={key} aria-label="Related articles">
              <h2 className="mb-3 text-xl font-bold text-gray-900">
                Related articles
              </h2>
              <ul className="list-disc space-y-2 pl-6">
                {block.value.map((article) => (
                  <li key={article.slug}>
                    <Link
                      to={`/knowledge/${article.slug}`}
                      className="text-blue-600 underline hover:text-blue-800"
                    >
                      {article.title}
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          );
        }

        return null;
      })}
    </div>
  );
}

export default KnowledgeContent;
