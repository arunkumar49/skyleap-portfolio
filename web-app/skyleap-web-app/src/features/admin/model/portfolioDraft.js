import * as site from '../../../content/site.js'

function entries(items) {
  return items.map((item, index) => ({ ...item, rowKey: index }))
}

export function createDraft(owner) {
  const { profile, background } = site
  const [firstName, ...rest] = profile.name.split(' ')
  const [degree, college] = background.education.split(' · ')
  const [course, stream] = degree.split(', ')
  const [period, summary] = background.experience.split(' · ')
  const history = owner?.experienceHistory ?? site.experience.map((job) => ({
    jobTitle: job.role,
    company: job.company,
    description: job.summary,
    startDate: '',
    endDate: job.period === 'Present' ? null : '',
  }))

  return {
    general: {
      firstName: owner?.firstName ?? firstName,
      lastName: owner?.lastName ?? rest.join(' '),
      role: owner?.role ?? profile.role,
      company: owner?.company ?? profile.company,
      headline: owner?.headline ?? Object.values(profile.heroIntro).join(''),
      portraitUrl: site.links.portraitUrl ?? '',
      resumeUrl: site.links.resumeUrl ?? '',
    },
    about: {
      bio: owner?.bio ?? profile.aboutIntro,
      secondary: profile.aboutSecondary,
      focusAreas: owner?.focusAreas ?? [],
      languages: owner?.languageList ?? background.languages.split(', '),
    },
    education: entries(owner?.qualifications ?? [{ college, course, stream }]),
    experience: {
      period: owner?.period ?? period,
      summary: owner?.summary ?? summary,
      history: entries(history),
    },
    skills: entries(owner?.skillGroups ?? site.skillGroups),
    projects: entries(site.projects),
    research: entries(site.research),
    writing: entries(site.writing),
    contact: {
      email: owner?.email ?? profile.email,
      location: owner?.location ?? '',
      timezone: owner?.timezone ?? '',
      openTo: owner?.openTo ?? profile.status,
      topics: site.contactTopics,
    },
    social: { linkedin: owner?.links.linkedin ?? '', github: owner?.links.github ?? '' },
  }
}

const collectionKeys = {
  education: 'qualifications',
  skills: 'categories',
  projects: 'projects',
  research: 'research',
  writing: 'writing',
}

const apiFields = {
  firstName: 'first_name',
  lastName: 'last_name',
  portraitUrl: 'portrait_url',
  resumeUrl: 'resume_url',
  focusAreas: 'focus_areas',
  openTo: 'open_to',
  history: 'experience_history',
  jobTitle: 'job_title',
  startDate: 'start_date',
  endDate: 'end_date',
  caseStudyUrl: 'case_study_url',
}

const formFields = Object.fromEntries(Object.entries(apiFields).map(([form, api]) => [api, form]))
const optionalUrls = ['portrait_url', 'resume_url', 'case_study_url', 'linkedin', 'github']

function mapFields(value, names) {
  const pairs = Object.entries(value).filter(([key]) => key !== 'rowKey')
  return Object.fromEntries(pairs.map(([key, item]) => [names[key] ?? key, item]))
}

export function fromSection(id, data) {
  const collection = collectionKeys[id]
  if (id === 'skills') return entries(data.categories.map(({ category, skills }) => ({ title: category, items: skills })))
  if (collection) return entries(data[collection].map((item) => mapFields(item, formFields)))
  const draft = mapFields(data, formFields)
  if (id === 'experience') draft.history = entries(draft.history.map((row) => mapFields(row, formFields)))
  return draft
}

function toRow(value) {
  const row = mapFields(value, apiFields)
  for (const key of optionalUrls) {
    if (row[key] === '') row[key] = null
  }
  return row
}

export function toSection(id, draft) {
  const collection = collectionKeys[id]
  if (id === 'skills') return { categories: draft.map(({ title, items }) => ({ category: title, skills: items })) }
  if (collection) {
    return {
      [collection]: draft.map((item) => {
        const row = toRow(item)
        if (id === 'projects' && row.visual !== 'flow') row.flow = null
        return row
      }),
    }
  }
  const data = toRow(draft)
  if (id === 'experience') data.experience_history = draft.history.map(toRow)
  return data
}
