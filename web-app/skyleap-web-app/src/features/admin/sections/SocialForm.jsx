import FormField from '../components/FormField.jsx'

export default function SocialForm(props) {
  return (
    <div className="admin-grid">
      <FormField {...props} name="linkedin" label="LinkedIn URL" type="url" maxLength={300} optional />
      <FormField {...props} name="github" label="GitHub URL" type="url" maxLength={300} optional />
    </div>
  )
}
