// ACTOVYN adaptation of React Bits AnimatedContent. See LICENSE.md.
import { useLayoutEffect, useRef, type ReactNode } from 'react'

export default function AnimatedContent({ children, reduced }: { children: ReactNode; reduced: boolean }) {
  const ref = useRef<HTMLDivElement>(null)

  useLayoutEffect(() => {
    if (reduced || !ref.current) return
    const animation = ref.current.animate(
      [{ opacity: 0, transform: 'translateY(9px)' }, { opacity: 1, transform: 'translateY(0)' }],
      { duration: 380, easing: 'cubic-bezier(.22,1,.36,1)' },
    )
    return () => animation.cancel()
  }, [reduced])

  return <div ref={ref}>{children}</div>
}
