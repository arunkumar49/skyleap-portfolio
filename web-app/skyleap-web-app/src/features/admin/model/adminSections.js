import GeneralForm from '../sections/GeneralForm.jsx'
import AboutForm from '../sections/AboutForm.jsx'
import EducationForm from '../sections/EducationForm.jsx'
import ExperienceForm from '../sections/ExperienceForm.jsx'
import SkillsForm from '../sections/SkillsForm.jsx'
import ProjectsForm from '../sections/ProjectsForm.jsx'
import ResearchForm from '../sections/ResearchForm.jsx'
import WritingForm from '../sections/WritingForm.jsx'
import ContactForm from '../sections/ContactForm.jsx'
import SocialForm from '../sections/SocialForm.jsx'

export const sections = [
  { id: 'general', label: 'General', title: 'General information', Form: GeneralForm },
  { id: 'about', label: 'About', title: 'About me', Form: AboutForm },
  { id: 'education', label: 'Education', title: 'Education', Form: EducationForm },
  { id: 'experience', label: 'Experience', title: 'Work experience', Form: ExperienceForm },
  { id: 'skills', label: 'Skills', title: 'Skills', Form: SkillsForm },
  { id: 'projects', label: 'Projects', title: 'Projects', Form: ProjectsForm },
  { id: 'research', label: 'Research', title: 'Research', Form: ResearchForm },
  { id: 'writing', label: 'Writing', title: 'Writing', Form: WritingForm },
  { id: 'contact', label: 'Contact', title: 'Contact details', Form: ContactForm },
  { id: 'social', label: 'Social', title: 'Social links', Form: SocialForm },
]
