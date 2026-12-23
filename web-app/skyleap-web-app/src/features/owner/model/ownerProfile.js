/*
 * Maps the GET /portfolio response to the shape the UI uses (camelCase) and
 * checks it at runtime, so a malformed response fails here with a clear error
 * instead of crashing a component mid-render.
 */

export class InvalidOwnerProfileError extends Error {
  constructor(field) {
    super(`Invalid owner profile field: ${field}`)
    this.name = 'InvalidOwnerProfileError'
    this.field = field
  }
}

function text(value, field) {
  if (typeof value !== 'string') throw new InvalidOwnerProfileError(field)
  return value
}

function textList(value, field) {
  if (!Array.isArray(value) || value.some((item) => typeof item !== 'string')) {
    throw new InvalidOwnerProfileError(field)
  }
  return value
}

// Links are rendered as <a href>, so only https URLs are accepted (the API
// enforces this too; this keeps the page safe if it ever does not).
function httpsUrl(value, field) {
  if (value === null || value === undefined) return null
  if (typeof value !== 'string' || !URL.canParse(value) || new URL(value).protocol !== 'https:') {
    throw new InvalidOwnerProfileError(field)
  }
  return value
}

const MONTH = /^\d{4}-(0[1-9]|1[0-2])$/

function month(value, field) {
  if (typeof value !== 'string' || !MONTH.test(value)) throw new InvalidOwnerProfileError(field)
  return value
}

function toExperienceEntry(entry, index) {
  const field = `experience_history[${index}]`
  if (entry === null || typeof entry !== 'object') throw new InvalidOwnerProfileError(field)
  return {
    startDate: month(entry.start_date, `${field}.start_date`),
    endDate: entry.end_date === null ? null : month(entry.end_date, `${field}.end_date`),
    jobTitle: text(entry.job_title, `${field}.job_title`),
    company: text(entry.company, `${field}.company`),
    description: text(entry.description, `${field}.description`),
  }
}

function list(value, field) {
  if (!Array.isArray(value)) throw new InvalidOwnerProfileError(field)
  return value
}

export function toOwnerProfile(json) {
  if (!json?.hero) throw new InvalidOwnerProfileError('hero')
  const { hero, about, contact, education, experience, skills, social } = json
  const firstName = text(hero.first_name, 'hero.first_name').trim()
  const lastName = text(hero.last_name, 'hero.last_name').trim()
  const name = [firstName, lastName].join(' ')
  const location = text(contact?.location ?? '', 'contact.location')
  const qualifications = education && list(education.qualifications, 'qualifications')
    .map((item) => ({
      course: text(item?.course, 'course'),
      stream: text(item?.stream, 'stream'),
      college: text(item?.college, 'college'),
    }))
  const languageList = about && textList(about.languages, 'languages')
  const period = experience && text(experience.period, 'period')
  const summary = experience && text(experience.summary, 'summary')

  return {
    name,
    firstName,
    lastName,
    qualifications,
    languageList,
    period,
    summary,
    initials: name.split(/\s+/).slice(0, 2).map((word) => word[0]).join('').toUpperCase(),
    role: text(hero.role, 'hero.role'),
    company: text(hero.company, 'hero.company'),
    headline: text(hero.headline, 'hero.headline'),
    email: contact && text(contact.email, 'contact.email'),
    openTo: contact && text(contact.open_to, 'contact.open_to'),
    location,
    locationShort: location.split(',')[0].trim(),
    timezone: text(contact?.timezone ?? '', 'contact.timezone'),
    bio: about && text(about.bio, 'about.bio'),
    focusAreas: textList(about?.focus_areas ?? [], 'focus_areas'),
    languages: languageList?.join(', '),
    education: qualifications?.map(({ course, stream, college }) => `${course}, ${stream} · ${college}`).join(' / '),
    experience: experience && [period, summary].join(' · '),
    experienceHistory: experience && list(experience.experience_history, 'experience_history')
      .map(toExperienceEntry),
    skillGroups: skills && list(skills.categories, 'categories').map((group) => ({
      title: text(group?.category, 'category'),
      items: textList(group?.skills, 'skills'),
    })),
    links: {
      linkedin: httpsUrl(social?.linkedin, 'social.linkedin'),
      github: httpsUrl(social?.github, 'social.github'),
    },
  }
}

const MONTH_NAMES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** "2022-07" -> "Jul 2022". Expects a value already checked by toOwnerProfile. */
export function formatMonth(value) {
  const [year, monthNumber] = value.split('-')
  return `${MONTH_NAMES[Number(monthNumber) - 1]} ${year}`
}

const sectionMappers = {
  hero(data) {
    const firstName = text(data.first_name, 'first_name')
    const lastName = text(data.last_name, 'last_name')
    return {
      firstName,
      name: [firstName, lastName].join(' '),
      initials: [firstName, lastName].map((part) => part[0]).join('').toUpperCase(),
      role: text(data.role, 'role'),
      company: text(data.company, 'company'),
      headline: text(data.headline, 'headline'),
      portraitUrl: httpsUrl(data.portrait_url, 'portrait_url'),
      resumeUrl: httpsUrl(data.resume_url, 'resume_url'),
    }
  },
  about(data) {
    return {
      bio: text(data.bio, 'bio'),
      aboutSecondary: text(data.secondary, 'secondary'),
      focusAreas: textList(data.focus_areas, 'focus_areas'),
      languages: textList(data.languages, 'languages').join(', '),
    }
  },
  education(data) {
    return {
      education: list(data.qualifications, 'qualifications').map(({ course, stream, college }) =>
        `${text(course, 'course')}, ${text(stream, 'stream')} · ${text(college, 'college')}`).join(' / '),
    }
  },
  experience(data) {
    return {
      experience: [text(data.period, 'period'), text(data.summary, 'summary')].join(' · '),
      experienceHistory: list(data.experience_history, 'experience_history').map(toExperienceEntry),
    }
  },
  skills(data) {
    return {
      skillGroups: list(data.categories, 'categories').map(({ category, skills }) => ({
        title: text(category, 'category'),
        items: textList(skills, 'skills'),
      })),
    }
  },
  contact(data) {
    const location = text(data.location, 'location')
    return {
      email: text(data.email, 'email'),
      location,
      locationShort: location.split(',')[0].trim(),
      openTo: text(data.open_to, 'open_to'),
      timezone: text(data.timezone, 'timezone'),
      topics: textList(data.topics, 'topics'),
    }
  },
  social(data) {
    return {
      links: {
        linkedin: httpsUrl(data.linkedin, 'linkedin'),
        github: httpsUrl(data.github, 'github'),
      },
    }
  },
  projects(data) {
    return { projects: list(data.projects, 'projects').map((project) => ({
      ...project,
      caseStudyUrl: httpsUrl(project.case_study_url, 'case_study_url'),
    })) }
  },
  research(data) {
    return { research: list(data.research, 'research') }
  },
  writing(data) {
    return { writing: list(data.writing, 'writing').map((post) => ({
      ...post,
      url: httpsUrl(post.url, 'url'),
    })) }
  },
}

export function mapPortfolioSection(section, data) {
  if (!data || typeof data !== 'object' || Array.isArray(data)) {
    throw new InvalidOwnerProfileError(section)
  }
  return sectionMappers[section](data)
}
