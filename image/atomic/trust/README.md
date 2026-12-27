An optional offline deployment can pin its **public** Ed25519 key at
`release.pem`. Keep its private counterpart offline, outside the checkout.
Without this key, the image requires a Sigstore bundle from the pinned
maplOS release workflow. Never use a test key in published media.
