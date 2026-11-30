import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

/** Report text from the Markdown files, rendered without adding any wording of its own.
 * Tables sit in a region that scrolls sideways on a phone instead of pushing the page wider. */
export function Md({ text, inline }: { text: string; inline?: boolean }) {
  return (
    <div className={inline ? 'md md--inline' : 'md'}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          table: ({ children }) => (
            <div className="md-table" role="region" aria-label="Table, scrolls sideways on small screens" tabIndex={0}>
              <table>{children}</table>
            </div>
          ),
        }}
      >
        {text}
      </ReactMarkdown>
    </div>
  );
}

export function Empty({ children }: { children: string }) {
  return <p className="empty">{children}</p>;
}
