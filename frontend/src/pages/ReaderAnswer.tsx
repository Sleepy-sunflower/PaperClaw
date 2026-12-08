import { memo } from "react";
import Markdown, { type Components } from "react-markdown";

const components: Components = {
  h1: ({ children }) => <h4>{children}</h4>,
  h2: ({ children }) => <h5>{children}</h5>,
  h3: ({ children }) => <h6>{children}</h6>,
  h4: ({ children }) => <h6>{children}</h6>,
  h5: ({ children }) => <h6>{children}</h6>,
  a: ({ children, href }) =>
    href && /^https?:\/\//i.test(href) ? (
      <a href={href} target="_blank" rel="noreferrer">
        {children}
      </a>
    ) : (
      <>{children}</>
    ),
  img: ({ alt }) => <>{alt}</>,
};

export const ReaderAnswer = memo(function ReaderAnswer({
  text,
}: {
  text: string;
}) {
  return (
    <div className="reader-answer">
      <Markdown components={components}>{text}</Markdown>
    </div>
  );
});
