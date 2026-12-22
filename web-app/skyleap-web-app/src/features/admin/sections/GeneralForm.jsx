import FormField from '../components/FormField.jsx'

export default function GeneralForm(props) {
  return (
    <div className="admin-grid">
      <FormField {...props} name="firstName" label="First name" />
      <FormField {...props} name="lastName" label="Last name" />
      <FormField {...props} name="role" label="Job title" />
      <FormField {...props} name="company" label="Company" />
      <FormField {...props} name="headline" label="Headline" type="textarea" rows={3} wide />
      <FormField {...props} name="portraitUrl" label="Profile photograph URL" type="url" optional />
      <FormField {...props} name="resumeUrl" label="Resume URL" type="url" optional />
    </div>
  )
}
