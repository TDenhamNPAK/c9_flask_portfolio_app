# Flask Portfolio App for The Profitable Programmer Students...
Flask Portfolio App for students @ Clever Programmer deployed from Cloud 9

[![Deploy to Heroku](https://www.herokucdn.com/deploy/button.png)](https://heroku.com/deploy)

## LIVE PORTFOLIO APP...
https://my-portfolio-with-flask.herokuapp.com/

## Scale+ target pipeline

`scale_plus_pipeline.py` scans job-market intent signals with Apify's Google Jobs
scraper and enriches each matching company with an executive contact from Apollo.

Set the API credentials as environment variables before running it:

```bash
export APIFY_TOKEN="your-apify-token"
export APOLLO_API_KEY="your-apollo-api-key"
python scale_plus_pipeline.py
```

By default, the script writes `scale_plus_target_pipeline.json`. Add one or more
custom searches with repeated `--query` flags:

```bash
python scale_plus_pipeline.py \
  --query "Controller multi-entity Texas" \
  --query "Accounting Manager internal controls" \
  --output leads.json
```
