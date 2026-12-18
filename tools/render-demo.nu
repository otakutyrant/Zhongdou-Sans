#!/usr/bin/env nu

# Preserve native diagnostics and fail before consuming an incomplete generated artifact.
def checked [command: closure] {
  let result = do $command | complete
  if $result.stdout != "" { print --no-newline $result.stdout }
  if $result.stderr != "" { print --stderr --no-newline $result.stderr }
  if $result.exit_code != 0 { error make {msg: $"Render command failed with exit code ($result.exit_code)."} }
}

# Build the derivative font and render its committed README specimen.
def main [--output-dir: path] {
  let project_root = (^git rev-parse --show-toplevel | str trim)
  let build_dir = ($project_root | path join "build")
  let destination = if ($output_dir | is-empty) {
    $project_root | path join "images"
  } else {
    $output_dir | path expand
  }
  let output_path = ($destination | path join "demo.png")
  let input_font = ($project_root | path join "fonts" "variable" "ZhudouSansVF.ttf")
  let output_font = ($build_dir | path join "ZhongdouSansVF.ttf")
  let demo_page = ($project_root | path join "demo" "index.html")

  if (which chromium | is-empty) or (which oxipng | is-empty) {
    error make {
      msg: "Missing demo tools. Run this script with `nix develop -c nu tools/render-demo.nu`."
    }
  }

  mkdir $build_dir $destination
  checked { ^uv run python ($project_root | path join "tools" "build_font.py") $input_font $output_font }
  checked { ^nu ($project_root | path join "tools" "render-title.nu") --output-dir $destination }

  # A fresh profile prevents extensions and user preferences from affecting pixels.
  let chromium_profile = (^mktemp -d --tmpdir "zhongdou-demo.XXXXXX" | str trim)
  let demo_url = $"file://($demo_page)"
  let chromium_arguments = [
    "--headless=new"
    "--disable-background-networking"
    "--disable-component-update"
    "--disable-default-apps"
    "--disable-gpu"
    "--disable-sync"
    "--force-device-scale-factor=1"
    "--hide-scrollbars"
    # #WORKAROUND: Hosted Ubuntu restricts Chromium's user namespace sandbox.
    # Date: 2026-12-18
    # Status: https://github.com/otakutyrant/Zhongdou-Sans/pull/1 Hosted sandbox passed; locked Layerer SSH authentication failed.
    # https://github.com/otakutyrant/Zhongdou-Sans/actions/runs/50238500082/job/154945143603
    # The local sandboxed specimen matched tracked bytes. Rerun the complete
    # hosted check, including specimens, after Layerer access is restored.
    "--no-first-run"
    "--no-pings"
    $"--user-data-dir=($chromium_profile)"
    "--virtual-time-budget=1500"
    "--window-size=2560,1440"
    $"--screenshot=($output_path)"
  ]

  try {
    checked { ^chromium ...$chromium_arguments $demo_url }
  } catch {|render_error|
    rm -r $chromium_profile
    error make { msg: $"Chromium could not render the demo: ($render_error.msg)" }
  }

  rm -r $chromium_profile
  checked { ^oxipng --opt max --strip safe --quiet $output_path }

  print $"Rendered ($output_path)"
}
