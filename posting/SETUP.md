# One-time setup

Only the account owner can do this. Keys go into the environment settings, never into a chat or a file in this repo.
Steps checked on 2 January 2027. Google and Meta rename buttons often.

## YouTube

1. Sign in to Google with the account that owns the channel. Open the
   [YouTube Data API page](https://console.cloud.google.com/apis/library/youtube.googleapis.com), make a project, and press **Enable**.
   Do the same for the [YouTube Analytics API](https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com), which gives the results.
2. Open the [Google Auth Platform](https://console.cloud.google.com/auth/overview) and choose **Personal**. Only you can then use
   it, Google doesn't need to review it, and the key doesn't run out after 7 days. This choice can't be changed later.
3. Choose **Web application**. Under the allowed redirect addresses, add `https://developers.google.com/oauthplayground`.
   Keep the client ID and client secret it shows. The secret is shown once.
4. Open the [OAuth Playground](https://developers.google.com/oauthplayground/). Press the gear, tick
   **Use your own OAuth credentials**, and enter the two values.
5. In the box for your own scopes, paste this line, then press **Authorize APIs** and pick the channel:
   `https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/yt-analytics.readonly https://www.googleapis.com/auth/yt-analytics-monetary.readonly`

   They allow uploading, seeing the channel, seeing views and watch time, and seeing ad results. The last three can only read.
6. Press **Exchange authorization code for tokens** and copy the **Refresh token**.

Save as `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET` and `YOUTUBE_REFRESH_TOKEN`.

## Instagram

1. Make the page a professional account (creator or business) and keep it public.
2. On [Meta for Developers](https://developers.facebook.com/apps/), press **Create App** and make a Business app with Instagram.
3. Open **API setup with Instagram login** and press **Add all required permissions**. Check that
   `instagram_business_content_publish` (posting) and `instagram_business_manage_insights` (results) are in the list.
4. Under **Generate access tokens**, press **Add account**, sign in to the page, and copy the token.

Save as below. It lasts 60 days. Meta's review isn't needed for your own account.

## Where the keys go in a Claude cloud project

Open the project's cloud environment settings.

- **Instagram:** under **Network secrets**, save the token for `graph.instagram.com`, sent as
  `Authorization: Bearer <token>`. Claude then uses it without seeing it. Run the tool with any placeholder in
  `INSTAGRAM_TOKEN`. If there is no such section, save it as the environment variable `INSTAGRAM_TOKEN` and
  allow `graph.instagram.com`.
- **YouTube:** save the three values as environment variables. Google needs them inside the message, so a network
  secret can't be used. Anyone who can use that environment can read them.

New environment variables need a new session.

Then run `python3 posting/post.py whoami`.

## Sources

[YouTube upload rules](https://developers.google.com/youtube/v3/docs/videos),
[Google personal apps](https://support.google.com/cloud/answer/15549945),
[Instagram setup](https://developers.facebook.com/documentation/development/create-an-app/instagram-use-case),
[Instagram publishing](https://developers.facebook.com/documentation/instagram-platform/content-publishing),
[Instagram results](https://developers.facebook.com/documentation/instagram-platform/insights),
[YouTube results](https://developers.google.com/youtube/analytics/reference/reports/query),
[app review](https://developers.facebook.com/docs/instagram-platform/app-review)
