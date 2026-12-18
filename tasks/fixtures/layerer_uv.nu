#!/usr/bin/env -S nu --no-config-file
use std/assert

def main [operation: string, --frozen] {
    assert equal $operation sync
    assert $frozen
    assert ($env.LAYERER_DEPLOY_KEY? == null) "uv inherited the deploy key secret"
    let keys = glob ($env.TMPDIR | path join "layerer-ci.*" identity)
    assert equal ($keys | length) 1
    let key = $keys | first
    assert ((open --raw $key) == (open --raw $env.FIXTURE_ORIGINAL)) "SSH key bytes changed"
    assert equal (^stat -c '%a' $key | str trim) "600"
    assert equal (^stat -c '%a' ($key | path dirname) | str trim) "700"
    let parsed = ^ssh-keygen -y -P "" -f $key | complete
    assert equal $parsed.exit_code 0
    let command = $env.GIT_SSH_COMMAND
    assert ($command | str contains $"-i '($key)'")
    assert ($command | str contains "StrictHostKeyChecking=yes")
    assert ($command | str contains "IdentitiesOnly=yes")
    assert ($command | str contains "BatchMode=yes")
    assert equal $env.GIT_CONFIG_KEY_0 "url.ssh://git@github.com/otakutyrant/layerer.insteadOf"
    assert equal $env.GIT_CONFIG_VALUE_0 "https://github.com/otakutyrant/layerer"
    assert equal $env.GIT_TERMINAL_PROMPT "0"
    "called" | save $env.FIXTURE_TRACE
    exit ($env.FIXTURE_UV_EXIT | into int)
}
