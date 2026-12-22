import FormField from '../components/FormField.jsx'
import TagInput from '../components/TagInput.jsx'

export default function ContactForm(props) {
  return (
    <div className="admin-grid">
      <FormField {...props} name="email" label="Email" type="email" />
      <FormField {...props} name="openTo" label="Availability" />
      <FormField {...props} name="location" label="Location" optional />
      <FormField {...props} name="timezone" label="Time zone" optional />
      <TagInput {...props} name="topics" label="Discussion topics" />
    </div>
  )
}
