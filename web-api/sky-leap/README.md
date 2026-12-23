# Portfolio administrator access

Configure `USER_POOL_ID`, `CLIENT_ID`, and `AWS_REGION` for the Cognito pool
used by the frontend. The Admin API checks the `admins` group by default.
Set `COGNITO_ADMIN_GROUP` to use a different group.

Create the group in Cognito and add only the accounts approved to manage the
portfolio. After changing membership, have the user sign in again to receive
an updated access token. The API checks the signed claims on each request.
An access token issued before removal can retain its role until it expires.

See [Cognito user groups](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools-user-groups.html)
and [access-token claims](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-the-access-token.html).
