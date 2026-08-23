import { BookOpenText, ExternalLink } from 'lucide-react'
import type { Citation } from '../types/chat'

interface CitationListProps {
  citations?: Citation[]
}

export default function CitationList({ citations = [] }: CitationListProps) {
  if (!citations.length) {
    return null
  }

  return (
    <div className="mt-3 rounded-xl border border-slate-200/80 bg-white/80 p-3 dark:border-slate-700/80 dark:bg-slate-900/70">
      <p className="mb-2 inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-300">
        <BookOpenText className="h-3.5 w-3.5" />
        Clinical references
      </p>
      <ul className="space-y-2 text-xs text-slate-600 dark:text-slate-300">
        {citations.map((citation) => (
          <li key={citation.id} className="rounded-lg border border-slate-200/60 bg-slate-50/70 p-2 dark:border-slate-700/60 dark:bg-slate-800/60">
            <div className="flex items-start justify-between gap-2">
              <div className="flex-1 min-w-0">
                <p className="font-semibold text-slate-700 dark:text-slate-200 truncate">
                  {citation.title || citation.source}
                </p>
                <p className="line-clamp-2 mt-1">{citation.excerpt}</p>
                <div className="mt-1 flex items-center gap-2 text-[10px] text-slate-500 dark:text-slate-400">
                  <span>Score: {Math.round(citation.retrieval_score * 100)}%</span>
                  {citation.verified && (
                    <span className="inline-flex items-center gap-1 text-green-600 dark:text-green-400">
                      <span className="h-1.5 w-1.5 rounded-full bg-green-500" />
                      Verified
                    </span>
                  )}
                </div>
              </div>
              {citation.url && (
                <a
                  href={citation.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-md text-slate-400 hover:text-slate-600 hover:bg-slate-200/50 dark:hover:bg-slate-700/50"
                  aria-label="View source"
                >
                  <ExternalLink className="h-3.5 w-3.5" />
                </a>
              )}
            </div>
          </li>
        ))}
      </ul>
    </div>
  )
}