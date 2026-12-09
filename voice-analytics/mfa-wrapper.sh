#!/usr/bin/env bash

exec conda run \
    --no-capture-output \
    -n voice-mfa \
    mfa "$@"