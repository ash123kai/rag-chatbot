import { useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import remarkMath from 'remark-math'
import rehypeKatex from 'rehype-katex'
import rehypeHighlight from 'rehype-highlight'
import delphi from 'highlight.js/lib/languages/delphi'
import { Check, Copy } from 'lucide-react'

/**
 * LLMs frequently emit LaTeX that KaTeX rejects, which then renders as raw red
 * source. Normalize the most common cases so formulas actually render.
 */
function normalizeMath(input) {
  let s = input
  s = s.replace(/\\\[([\s\S]+?)\\\]/g, (_m, e) => `$$${e}$$`)
  s = s.replace(/\\\(([\s\S]+?)\\\)/g, (_m, e) => `$${e}$`)
  s = s.replace(/\\text\{([^{}]*)\}/g, (_m, inner) => `\\text{${inner.replace(/(?<!\\)_/g, '\\_')}}`)
  return s
}

const KATEX_OPTIONS = { throwOnError: false, strict: false }

// Structured Text / SCL are Pascal-derived, so reuse the Delphi grammar to give
// PLC code sensible highlighting (known languages like json/xml still work too).
const HIGHLIGHT_OPTIONS = {
  detect: false,
  ignoreMissing: true,
  languages: { delphi, pascal: delphi, scl: delphi, st: delphi, iecst: delphi, structuredtext: delphi },
}

function languageOf(children) {
  const child = Array.isArray(children) ? children[0] : children
  const cls = child?.props?.className || ''
  const m = /language-([\w-]+)/.exec(cls)
  return m ? m[1] : ''
}

/** Fenced code block with a language label and a copy button. */
function CodeBlock({ children }) {
  const preRef = useRef(null)
  const [copied, setCopied] = useState(false)
  const lang = languageOf(children)

  const copy = async () => {
    const text = preRef.current?.innerText ?? ''
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      setTimeout(() => setCopied(false), 1500)
    } catch {
      /* clipboard unavailable */
    }
  }

  return (
    <div className="code-block">
      <div className="code-block__bar">
        <span className="code-block__lang">{lang || 'code'}</span>
        <button type="button" onClick={copy} className="code-block__copy">
          {copied ? <Check className="size-3.5" /> : <Copy className="size-3.5" />}
          {copied ? 'Copied' : 'Copy'}
        </button>
      </div>
      <pre ref={preRef}>{children}</pre>
    </div>
  )
}

/** Render an assistant answer: markdown + KaTeX math + highlighted code. */
export function Markdown({ children }) {
  const content = typeof children === 'string' ? normalizeMath(children) : children
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm, remarkMath]}
      rehypePlugins={[[rehypeKatex, KATEX_OPTIONS], [rehypeHighlight, HIGHLIGHT_OPTIONS]]}
      components={{
        a: (props) => <a {...props} target="_blank" rel="noreferrer" />,
        pre: CodeBlock,
      }}
    >
      {content}
    </ReactMarkdown>
  )
}
