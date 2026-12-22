import FormField from '../components/FormField.jsx'
import TagInput from '../components/TagInput.jsx'

export default function AboutForm(props) {
  return (
    <div className="admin-grid">
      <FormField {...props} name="bio" label="Biography" type="textarea" rows={5} wide />
      <FormField {...props} name="secondary" label="Secondary biography" type="textarea" rows={4} optional wide />
      <TagInput {...props} name="focusAreas" label="Focus areas" />
      <TagInput {...props} name="languages" label="Languages" />
    </div>
  )
}
