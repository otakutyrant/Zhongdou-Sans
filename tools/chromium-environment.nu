# Give every headless render a private user environment and font cache.
export def prepare-chromium-environment [profile: path] {
  let home = $profile | path join home
  let cache = $profile | path join cache
  let config = $profile | path join config
  let data = $profile | path join data
  mkdir $home $cache $config $data
  {
    HOME: $home
    XDG_CACHE_HOME: $cache
    XDG_CONFIG_HOME: $config
    XDG_DATA_HOME: $data
    FONTCONFIG_PATH: $config
    FC_LANG: "zh-cn"
    LC_ALL: "C.UTF-8"
  }
}
