# Security and privacy

## What is in place

- **Secrets** are only in `.env`, which Git ignores. An invalid key is never shown in an error.
- **Services** need an API key, and by default listen on this computer only.
- **Uploads:** JPEG and PNG only, checked by content, with a size limit. Photos are encoded again, which removes their metadata such as the location.
- **Photos** are not stored by default. A borderline photo is kept until the supervisor decides, or until `retention_days`. Expired photos are deleted when a service starts or saves a photo.
- **Logs** never contain photos, keys or the model's text.
- **Answers are checked:** a model answer that does not match the schema counts as a failure.

## Known limits

- **No login.** Anyone who can open the page can decide a case.
- **No identity.** A person who is denied can try again, and reloading the page resets the failed attempts.
- **No HTTPS.** Add it, and a login, before using the product on a network.

## Model server

Do not open its port to the network. If it runs on another machine, use an SSH tunnel and keep `model.host` as it is (8080 is `model.port`):

```
ssh -L 8080:127.0.0.1:8080 user@server
```

## Before real use

MediaPipe's model cards say these models are not intended for life-critical decisions. A real deployment also needs a legal review, because it makes automated decisions about workers from photos of their faces.
