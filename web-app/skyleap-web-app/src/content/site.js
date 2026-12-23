/*
 * All text shown on the site lives here, so content edits never touch markup.
 * Facts come from docs/rag/*.md (the same source the RAG chatbot uses).
 *
 * Optional values set to null are hidden on the site until you fill them in.
 */

export const profile = {
  name: 'Arun Kumar P',
  initials: 'AK',
  role: 'Senior Software Engineer',
  company: 'Scalian Group India',
  email: 'arxx.kxxxr@skyleap.in',
  status: 'Open to collaborations',
  snippet: 'print("Hello, World!")',
  heroIntro: {
    before: 'I build software from FastAPI and React applications to ',
    highlight1: 'computer vision models',
    middle: ' and, right now, ',
    highlight2: 'RAG and agentic AI',
    after: ' systems on AWS and Azure.',
  },
  aboutIntro:
    'I’m a Senior Software Engineer and team lead at Scalian Group India. Since 2022 I’ve delivered 10 to 20 projects across web development, machine learning, computer vision, generative AI and the cloud.',
  aboutSecondary:
    'I started as a trainee straight after my engineering degree in Electronics and Communication, was promoted within about six months, and today lead a small team of developers while staying hands-on.',
}

// Location, timezone, focus areas and the LinkedIn/GitHub links come from the
// owner API (features/owner), not from this file.

// Set a value to show the link; null hides it everywhere.
export const links = {
  resumeUrl: null,
  portraitUrl: null,
}

export const background = {
  education: 'B.E., Electronics and Communication Engineering · Dayananda Sagar College of Engineering',
  experience: 'Since 2022 · 10 to 20 projects across web, ML, computer vision and cloud',
  languages: 'Kannada, English',
  openTo: 'Collaboration on AI, computer vision and RAG projects',
}

export const skillGroups = [
  {
    title: 'Machine learning & AI',
    items: ['Python', 'PyTorch', 'PyTorch Lightning', 'MLflow', 'Computer vision', 'Deep learning'],
  },
  {
    title: 'LLMs & agents',
    items: ['RAG', 'Agentic AI', 'Vector databases', 'Embeddings'],
  },
  {
    title: 'Web & cloud',
    items: ['FastAPI', 'Python', 'React', 'AWS', 'AWS SageMaker', 'Azure'],
  },
]

export const experience = [
  {
    period: 'Present',
    role: 'Senior Software Engineer & Team Lead',
    company: 'Scalian Group India',
    summary: 'Leading a small team of developers: technical decisions, solution design, code reviews and mentoring.',
  },
  {
    period: '~6 months in',
    role: 'Software Engineer',
    company: 'Yucca IT Solutions (later acquired by Scalian Group India)',
    summary: 'Delivered projects across FastAPI, React, machine learning, computer vision and the cloud.',
  },
  {
    period: '2022',
    role: 'Trainee Software Engineer',
    company: 'Yucca IT Solutions',
    summary: 'Joined right after the engineering degree and contributed to real projects early on.',
  },
]

/*
 * visual: 'flow' (pipeline diagram) | 'grid' (attention grid) | 'layers' (app architecture)
 * caseStudyUrl: null hides the "Read case study" link.
 */
export const projects = [
  {
    id: 'portfolio-rag-chatbot',
    category: 'Generative AI',
    title: 'Portfolio RAG chatbot',
    summary:
      'A retrieval-augmented chatbot that answers questions about my background by chunking documents, embedding them with Amazon Titan and searching a Pinecone index.',
    tags: ['Python', 'AWS Bedrock', 'Pinecone', 'FastAPI'],
    visual: 'flow',
    flow: {
      top: ['question'],
      middle: ['embed · Titan', 'search · Pinecone', 'rank · chunks'],
      bottom: ['prompt + context', 'answer'],
    },
    caseStudyUrl: null,
  },
  {
    id: 'product-image-tagging',
    category: 'Computer vision',
    title: 'Product image tagging',
    summary:
      'A vision model, trained on AWS SageMaker, that looks at product photos and predicts tags such as category, type, colour and style, replacing slow manual labelling.',
    tags: ['AWS SageMaker', 'Computer vision', 'Deep learning'],
    visual: 'grid',
    caseStudyUrl: null,
  },
  {
    id: 'web-applications',
    category: 'Web & backend',
    title: 'FastAPI and React applications',
    summary:
      'Web applications built and maintained with FastAPI and modern React front ends, deployed and run on AWS and Azure.',
    tags: ['Python', 'FastAPI', 'React', 'Azure'],
    visual: 'layers',
    caseStudyUrl: null,
  },
]

// Empty lists hide their sections. Add entries to show them.
// research: [{ id, title, body, focus: [] }]
export const research = []
// writing: [{ id, category, date, title, summary, url }]
export const writing = []

export const contactTopics = ['RAG & agentic AI', 'Computer vision', 'FastAPI & React']
