import type { RichText } from '../data/types'

interface RichTextViewProps {
  content: RichText
  strongClassName?: string
  monoClassName?: string
}

export function RichTextView({
  content,
  strongClassName = 'font-semibold text-ink',
  monoClassName = 'font-mono text-[0.92em] font-medium text-ink',
}: RichTextViewProps) {
  return (
    <>
      {content.map((segment, index) => {
        if (typeof segment === 'string') return <span key={index}>{segment}</span>
        const className = [segment.strong ? strongClassName : '', segment.mono ? monoClassName : '']
          .filter(Boolean)
          .join(' ')
        return segment.strong ? (
          <strong key={index} className={className}>
            {segment.text}
          </strong>
        ) : (
          <span key={index} className={className}>
            {segment.text}
          </span>
        )
      })}
    </>
  )
}
