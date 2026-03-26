import { useEffect, useMemo, useState } from 'react';
import { useChat } from '@ai-sdk/react';
import { ChatArea } from '@/features/chat/components/ChatArea';
import { DeepInsightArea } from '@/features/chat/components/DeepInsightArea';
import { createChatTransport } from '@/features/chat/services/transport';
import { Sidebar, type ChatMode } from '@/components/Sidebar';
import type { ChatUIMessage } from '@/features/chat/types';

const MODE_PATHS: Record<ChatMode, string> = {
  search: '/',
  'deep-research': '/deep-research',
  'deep-insight': '/deep-insight',
};

function getModeFromPath(pathname: string): ChatMode {
  if (pathname === '/deep-research') {
    return 'deep-research';
  }

  if (pathname === '/deep-insight') {
    return 'deep-insight';
  }

  return 'search';
}

function App() {
  const [inputValue, setInputValue] = useState('');
  const [currentPath, setCurrentPath] = useState(() => window.location.pathname);
  const [selectedMessageId, setSelectedMessageId] = useState<string | undefined>(undefined);
  const [selectedSourceId, setSelectedSourceId] = useState<string | undefined>(undefined);

  const activeMode = useMemo(() => getModeFromPath(currentPath), [currentPath]);

  const transport = useMemo(() => createChatTransport(), []);

  const { messages, sendMessage, setMessages, status, stop, error } = useChat<ChatUIMessage>({
    transport,
    experimental_throttle: 30
  });

  const activeMessageId = useMemo(
    () => selectedMessageId ?? [...messages].reverse().find((message) => message.role === 'assistant')?.id,
    [messages, selectedMessageId]
  );

  const handleSubmit = () => {
    if (!inputValue.trim() || status === 'submitted' || status === 'streaming') {
      return;
    }

    sendMessage({ text: inputValue.trim() }, { body: { mode: activeMode } });
    setInputValue('');
  };

  const handleFollowup = (question: string) => {
    if (status === 'submitted' || status === 'streaming') {
      return;
    }

    sendMessage({ text: question }, { body: { mode: activeMode } });
    setSelectedMessageId(undefined);
    setSelectedSourceId(undefined);
  };

  const handleSelectMessage = (messageId: string) => {
    setSelectedMessageId(messageId);
  };

  const handleSelectSource = (sourceId: string) => {
    setSelectedSourceId(sourceId);
  };

  const handleModeChange = (mode: ChatMode) => {
    const nextPath = MODE_PATHS[mode];
    if (window.location.pathname === nextPath) {
      return;
    }

    window.history.pushState({}, '', nextPath);
    setCurrentPath(nextPath);
  };

  useEffect(() => {
    const handlePopState = () => setCurrentPath(window.location.pathname);
    window.addEventListener('popstate', handlePopState);

    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  const handleNewChat = () => {
    setMessages([]);
    setInputValue('');
    setSelectedMessageId(undefined);
    setSelectedSourceId(undefined);
  };

  return (
    <div className="flex h-screen w-full overflow-hidden bg-background text-foreground">
      <Sidebar
        activeMode={activeMode}
        onModeChange={handleModeChange}
        onNewChat={handleNewChat}
      />
      <main className="min-h-0 min-w-0 flex-1 overflow-hidden p-2 sm:p-3 lg:p-4">
        {activeMode === 'deep-insight' ? (
          <DeepInsightArea onNewChat={handleNewChat} />
        ) : (
          <ChatArea
            messages={messages}
            inputValue={inputValue}
            status={status}
            error={error}
            selectedMessageId={activeMessageId}
            selectedSourceId={selectedSourceId}
            onInputChange={setInputValue}
            onSubmit={handleSubmit}
            onStop={stop}
            onSelectMessage={handleSelectMessage}
            onFollowup={handleFollowup}
            onSelectSource={handleSelectSource}
            onNewChat={handleNewChat}
            isLoading={status === 'submitted' || status === 'streaming'}
            lastAssistantMessageId={[...messages].reverse().find((m: ChatUIMessage) => m.role === 'assistant')?.id}
          />
        )}
      </main>
    </div>
  );
}

export default App;
