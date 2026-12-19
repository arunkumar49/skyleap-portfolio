/*
 * Maps the GET /owner/{id} response to the shape the UI uses (camelCase) and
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

function optionalText(value, field) {
  return value == null ? null : text(value, field).trim() || null
}

function toAbout(json, profile) {
  const name = [optionalText(json.first_name, 'first_name'), optionalText(json.last_name, 'last_name')]
    .filter(Boolean).join(' ')
  const education = profile.education
  const experience = profile.experience
  const degree = [education?.course, education?.stream]
    .map((value) => optionalText(value, 'education')).filter(Boolean).join(', ')

  return {
    name: name || null,
    initials: name ? name.split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase() : null,
    role: optionalText(profile.role, 'role'),
    company: optionalText(profile.company, 'company'),
    email: optionalText(profile.public_email, 'public_email'),
    aboutIntro: optionalText(profile.bio, 'bio'),
    aboutSecondary: optionalText(profile.about_secondary, 'about_secondary'),
    portraitUrl: httpsUrl(profile.portrait_url, 'portrait_url'),
    resumeUrl: httpsUrl(profile.resume_url, 'resume_url'),
    education: [degree, optionalText(education?.college, 'college')].filter(Boolean).join(' · ') || null,
    experience: [optionalText(experience?.period, 'period'), optionalText(experience?.summary, 'summary')]
      .filter(Boolean).join(' · ') || null,
    languages: profile.languages == null ? null : textList(profile.languages, 'languages').join(', '),
    openTo: optionalText(profile.open_to, 'open_to'),
    skillGroups: profile.skills?.map((group) => ({
      title: text(group.category, 'category'),
      items: textList(group.skills, 'skills'),
    })),
    writing: profile.writing?.map((post) => ({
      id: text(post.id, 'writing.id'),
      title: text(post.title, 'writing.title'),
      category: text(post.category, 'writing.category'),
      date: text(post.date, 'writing.date'),
      summary: text(post.summary, 'writing.summary'),
      url: httpsUrl(post.url ?? '', 'writing.url'),
    })),
  }
}

export function toOwnerProfile(json) {
  const profile = json?.profile
  if (profile === null || typeof profile !== 'object') throw new InvalidOwnerProfileError('profile')

  // Older API versions omit these fields; treat a missing field as "not set".
  const location = text(profile.location ?? '', 'location')
  const links = profile.links ?? {}
  if (links === null || typeof links !== 'object') throw new InvalidOwnerProfileError('links')
  const history = profile.experience_history ?? []
  if (!Array.isArray(history)) throw new InvalidOwnerProfileError('experience_history')

  return {
    about: toAbout(json, profile),
    location,
    // "Bengaluru, Karnataka, India" -> "Bengaluru"
    locationShort: location.split(',')[0].trim(),
    timezone: text(profile.timezone ?? '', 'timezone'),
    focusAreas: textList(profile.focus_areas ?? [], 'focus_areas'),
    links: {
      linkedin: httpsUrl(links.linkedin, 'links.linkedin'),
      github: httpsUrl(links.github, 'links.github'),
    },
    experienceHistory: history.map(toExperienceEntry),
  }
}

const MONTH_NAMES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** "2022-07" -> "Jul 2022". Expects a value already checked by toOwnerProfile. */
export function formatMonth(value) {
  const [year, monthNumber] = value.split('-')
  return `${MONTH_NAMES[Number(monthNumber) - 1]} ${year}`
}
