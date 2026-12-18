use std/assert

def test-setup [directory: path, fixture: record] {
    let trace = $directory | path join called
    if ($trace | path exists) { rm $trace }
    let result = with-env {
        PATH: ([$directory] ++ $env.PATH)
        TMPDIR: $directory
        GITHUB_ACTIONS: "true"
        LAYERER_DEPLOY_KEY: $fixture.key
        FIXTURE_ORIGINAL: ($directory | path join original)
        FIXTURE_TRACE: $trace
        FIXTURE_UV_EXIT: ($fixture.uv_exit | into string)
    } {
        ^nur setup | complete
    }
    let output = $result.stdout + $result.stderr
    assert (not ($output | str contains "BEGIN OPENSSH PRIVATE KEY")) "setup printed private key material"
    assert equal ($trace | path exists) $fixture.uv_called $"($fixture.name): unexpected uv invocation"
    assert equal (glob ($directory | path join "layerer-ci.*") | length) 0 $"($fixture.name): private key directory was left behind"
    if $fixture.error == null {
        assert equal $result.exit_code 0 $"($fixture.name): ($output)"
    } else {
        assert ($result.exit_code != 0) $"($fixture.name): setup unexpectedly succeeded"
        assert ($output | str contains $fixture.error) $"($fixture.name): incorrect failure diagnostic"
    }
}

def main [] {
    let directory = ^mktemp --directory | str trim
    try {
        let original = $directory | path join original
        ^ssh-keygen -q -t ed25519 -N "" -f $original
        let private_key = open --raw $original
        let encrypted = $directory | path join encrypted
        ^ssh-keygen -q -t ed25519 -N "synthetic passphrase" -f $encrypted
        let mock_uv = $directory | path join uv
        cp tasks/fixtures/layerer_uv.nu $mock_uv
        ^chmod 700 $mock_uv
        let invalid_key = "LAYERER_DEPLOY_KEY must contain a valid, unencrypted SSH private key."
        for fixture in [
            {name: lf, key: $private_key, uv_exit: 0, uv_called: true, error: null}
            {name: missing-lf, key: ($private_key | str trim --right --char "\n"), uv_exit: 0, uv_called: true, error: null}
            {name: crlf, key: ($private_key | str replace --all "\n" "\r\n"), uv_exit: 0, uv_called: true, error: null}
            {name: corrupt, key: "corrupt synthetic key", uv_exit: 0, uv_called: false, error: $invalid_key}
            {name: encrypted, key: (open --raw $encrypted), uv_exit: 0, uv_called: false, error: $invalid_key}
            {name: missing, key: "", uv_exit: 0, uv_called: false, error: "Configure the read-only LAYERER_DEPLOY_KEY Actions secret"}
            {name: uv-failure, key: $private_key, uv_exit: 42, uv_called: true, error: "Locked dependency installation failed."}
        ] {
            test-setup $directory $fixture
        }
    } catch {|failure|
        rm -r $directory
        error make {msg: $failure.msg}
    }
    rm -r $directory
}
