export function createPreviewConversations() {
  const now = Date.now()
  const sample = [
    {
      id: 'rahul', name: 'Rahul Sharma', email: 'rahul@example.com', initials: 'RS', unread: 0,
      messages: [
        [false, 'Hi Arun! I came across your portfolio and really liked your RAG work.', 35],
        [true, 'Thanks, Rahul! Glad you found it interesting.', 25],
        [false, 'Would you be open to discussing a potential collaboration?', 2],
      ],
    },
    {
      id: 'priya', name: 'Priya Rao', email: 'priya@example.com', initials: 'PR', unread: 2,
      messages: [
        [false, 'Hello! I’m working on a computer vision project.', 21],
        [false, 'Can we discuss some ideas?', 15],
      ],
    },
    {
      id: 'john', name: 'John Smith', email: 'john@example.com', initials: 'JS', unread: 0,
      messages: [
        [false, 'Could you share more about your portfolio stack?', 95],
        [true, 'Of course! I use React, FastAPI and AWS for this project.', 78],
        [false, 'Thank you for the details!', 60],
      ],
    },
    {
      id: 'ananya', name: 'Ananya Patel', email: 'ananya@example.com', initials: 'AP', unread: 1,
      messages: [[false, 'Hi! I’d like to connect about an AI engineering opportunity.', 150]],
    },
  ]

  return sample.map(({ messages, ...conversation }) => ({
    ...conversation,
    messages: messages.map(([outgoing, text, minutesAgo], index) => ({
      id: `${conversation.id}-${index}`,
      outgoing,
      text,
      sentAt: new Date(now - minutesAgo * 60_000).toISOString(),
    })),
  }))
}
