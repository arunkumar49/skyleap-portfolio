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
