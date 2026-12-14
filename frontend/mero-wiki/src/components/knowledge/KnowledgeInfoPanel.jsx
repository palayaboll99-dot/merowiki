function KnowledgeInfoPanel({ fields = [] }) {
  if (fields.length === 0) return null;

  return (
    <aside className="h-fit overflow-hidden rounded-xl border border-gray-200 bg-white">
      <h2 className="border-b border-gray-200 bg-gray-50 px-4 py-3 text-lg font-semibold text-gray-900">
        At a glance
      </h2>
      <dl className="divide-y divide-gray-100">
        {fields.map((field, index) => (
          <div
            key={`${field.label}-${index}`}
            className="grid grid-cols-[minmax(6rem,0.8fr)_minmax(0,1.2fr)] gap-3 px-4 py-3 text-sm"
          >
            <dt className="font-semibold text-gray-700">{field.label}</dt>
            <dd className="min-w-0 break-words text-gray-600">
              {field.image?.url ? (
                <img
                  src={field.image.url}
                  alt={field.image.alt || ""}
                  className="max-h-52 max-w-full rounded-lg object-cover"
                  loading="lazy"
                />
              ) : field.link ? (
                <a
                  href={field.link}
                  target="_blank"
                  rel="noreferrer"
                  className="text-blue-600 underline"
                >
                  {field.value || field.link}
                </a>
              ) : (
                field.value
              )}
            </dd>
          </div>
        ))}
      </dl>
    </aside>
  );
}

export default KnowledgeInfoPanel;
