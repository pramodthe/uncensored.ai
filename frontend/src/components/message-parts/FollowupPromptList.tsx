import { motion } from 'framer-motion';
import { ArrowRight } from 'lucide-react';
import { useRef } from 'react';

import { GenerativeSection } from '@/features/generative-ui/components/GenerativeSection';
import { cn } from '@/lib/utils';

interface FollowupPromptListProps {
  suggestions: string[];
  onFollowup: (suggestion: string) => void;
  isLoading?: boolean;
  variant?: 'chat' | 'generative';
}

export function FollowupPromptList({
  suggestions,
  onFollowup,
  isLoading = false,
  variant = 'generative',
}: FollowupPromptListProps) {
  const buttonRefs = useRef<Array<HTMLButtonElement | null>>([]);

  if (suggestions.length === 0) {
    return null;
  }

  const handleArrowNav = (event: React.KeyboardEvent<HTMLButtonElement>, index: number) => {
    if (!['ArrowRight', 'ArrowLeft', 'ArrowDown', 'ArrowUp'].includes(event.key)) {
      return;
    }

    event.preventDefault();
    const dir = event.key === 'ArrowRight' || event.key === 'ArrowDown' ? 1 : -1;
    const nextIndex = (index + dir + suggestions.length) % suggestions.length;
    buttonRefs.current[nextIndex]?.focus();
  };

  const content = (
    <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
      {suggestions.map((suggestion, index) => (
        <motion.button
          key={suggestion}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: index * (variant === 'chat' ? 0.1 : 0.06), duration: variant === 'chat' ? 0.3 : 0.24 }}
          onClick={() => onFollowup(suggestion)}
          disabled={isLoading}
          ref={(element) => {
            buttonRefs.current[index] = element;
          }}
          onKeyDown={(event) => handleArrowNav(event, index)}
          className={cn(
            'group text-left transition-all duration-300',
            'hover:bg-card active:scale-[0.99]',
            'disabled:cursor-not-allowed disabled:opacity-50',
            variant === 'chat'
              ? 'rounded-[1.35rem] border border-border/60 bg-paper-elevated px-4 py-3 text-[0.98rem] text-foreground'
              : 'flex items-center justify-between rounded-[1.55rem] border border-border/60 bg-background/65 px-4 py-3 text-[0.98rem] text-foreground'
          )}
        >
          <span>{suggestion}</span>
          {variant === 'chat' ? (
            <span className="ml-2 opacity-0 transition-opacity group-hover:opacity-100">→</span>
          ) : (
            <ArrowRight className="h-4 w-4 shrink-0 opacity-0 transition-opacity group-hover:opacity-100" />
          )}
        </motion.button>
      ))}
    </div>
  );

  if (variant === 'chat') {
    return (
      <div className="mt-6 space-y-3">
        <p className="px-1 text-[0.82rem] uppercase tracking-[0.16em] text-muted-foreground">
          Follow-up questions
        </p>
        {content}
      </div>
    );
  }

  return (
    <GenerativeSection
      eyebrow={<span>Follow-ups</span>}
      title="Keep exploring"
      description="Suggested next questions generated for this answer."
    >
      {content}
    </GenerativeSection>
  );
}
