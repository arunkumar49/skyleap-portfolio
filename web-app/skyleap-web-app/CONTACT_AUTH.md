# Contact sign-in

The Contact and Sign in pages use AWS Amplify JS v6 with an existing Cognito user pool. Guests can open `/signin` from the navbar, or sign in on the Contact page. Both pages render the same sign-in card locally. Successful sign-in or registration through the navbar returns the user to the original page. Direct visits to `/signin` return to Home. Social sign-in still uses `/contact` as the registered callback and then returns the navbar user to the original page using Amplify's custom OAuth state. Sign-in initiated on Contact stays on Contact.

Email sign-out stays on the current page. Social sign-out temporarily stores the original page in session storage, uses the existing `/contact` logout callback, and then restores the saved page. The saved destination expires after five minutes and is removed when read. Protected routes continue to enforce authentication.

## Public configuration

Copy the Cognito entries from [.env.example](.env.example) into the frontend's `.env.local`. Keep the existing owner API settings. Set the same variables in the production build environment.

| Variable | Value |
| --- | --- |
| VITE_COGNITO_USER_POOL_ID | Cognito user pool ID |
| VITE_COGNITO_CLIENT_ID | Public SPA app client ID, with no client secret |
| VITE_COGNITO_DOMAIN | Cognito domain hostname only, without protocol, path or trailing slash |
| VITE_COGNITO_MICROSOFT_PROVIDER | Exact Cognito OIDC provider name. Defaults to `Microsoft` |

Vite builds these values into public JavaScript. Keep provider secrets in Cognito. Never copy the backend environment file into this project.

## Cognito

1. Use a public SPA client. Enable the authorization code grant and scopes `openid`, `email`, and `profile`. Grant the client read access to the mapped profile attributes. Use the same client ID for future FastAPI validation.
2. Register `http://localhost:5173/contact` as both an allowed callback and sign-out URL. Register the exact HTTPS production origin plus `/contact` for production. Configure the host to serve the SPA on a direct request to that path. The app uses the current origin and a fixed path.
3. Configure [Google and Login with Amazon](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools-social-idp.html) and [Microsoft through OIDC](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools-oidc-idp.html). Register `https://<cognito-domain>/oauth2/idpresponse` with each upstream provider. Use the Microsoft issuer appropriate for your tenant. Enable all three providers and Cognito on the app client. Map email and name when available. Only map verified status from a trustworthy verification claim.
4. For [passwordless email](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-authentication-flow-methods.html), use a compatible pool tier, email as the username, self-registration, email confirmation by code, and no additional required profile fields. Enable `EMAIL_OTP` as a first factor and `ALLOW_USER_AUTH` on the client. Mandatory MFA is incompatible with this passwordless flow. Check email delivery and quota settings before rollout.
5. Review [session persistence](https://docs.amplify.aws/react/build-a-backend/auth/connect-your-frontend/manage-user-sessions/) and refresh token lifetime. Amplify's default persistent browser storage is accessible to JavaScript. Restrict third-party scripts and use a content security policy. Accounts from different providers are not automatically linked by email.

## Local checks

Run `npm ci` then `npm run dev` from this directory. Restart Vite when configuration changes. Visit `http://localhost:5173/contact`.

- Check light and dark themes, keyboard navigation, and the locked form.
- Open `/signin` using the navbar and directly. Check the mobile layout and that the account avatar replaces the Sign in button after authentication.
- Try each provider, including cancellation. Check that successful sign-in from the navbar returns to the original page (Home, Projects, About or Contact), and sign-in initiated on Contact stays there.
- Use a test inbox for first registration and returning sign-in. Check a wrong code and retry. If confirmation requires another code, use the newest code.
- Check prefilled fields, refresh, reopen the browser, and sign out from the header. Verified emails are read-only.
- Sign out from Home, Projects, About and Contact using both email and social sessions. Check that each public page remains the current page after sign-out.
- Run `npm run lint` and `npm run build`.

No database migration is needed. The contact details remain public. The gate controls the UI and the form still opens a mail draft. There is no delivery confirmation or server-side access control for contact messages in this change.
