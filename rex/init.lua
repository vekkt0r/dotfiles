rex.bind("ctrl+m", "pane.send_key", { key = "enter" })

rex.action({
  name = "copy_mode",
  title = "Open Scrollback in Pager",
  run = function(ctx, args)
    local terminal = "com.superlogical.terminal"
    local res, err = rex.block.call(terminal, "format", { format = "vt", trim = true, unwrap = true })
    if not res or not res.content then
      return
    end

    local tmp = os.tmpname()
    local f = io.open(tmp, "w")
    if not f then
      return
    end
    f:write(res.content)
    f:close()

    local layer, err = rex.session.new_layer({
      bounds = { 0.05, 0.05, 0.9, 0.9 },
      focus = true,
      layout = rex.layout.block({
        flavor = "com.superlogical.terminal.shell",
        options = {
          command = {
            "sh",
            "-c",
            string.format("less -R +G %s && rm -f %s", tmp, tmp),
          },
        },
      }),
    })
    if err then
      error(err, 0)
    end
  end,
})

rex.bind("ctrl+x>[", "copy_mode")
-- rex.bind("copy_mode//", "client.find.open")
-- rex.bind("copy_mode/n", "client.find.next")
-- rex.bind("copy_mode/shift+n", "client.find.previous")
--
-- -- rex.bind("copy_mode/j", "client.scroll.page_up")
-- -- rex.bind("copy_mode/k", "client.scroll.page_down")
-- rex.bind("copy_mode/z", "pane.zoom")
-- rex.bind("copy_mode/[", "client.prompt.previous")
-- rex.bind("copy_mode/]", "client.prompt.next")

-- tmux bindings
rex.bind("ctrl+x>c", "client.tab.new")
rex.bind("ctrl+x>n", "client.tab.next")
rex.bind("ctrl+x>p", "client.tab.previous")
for n = 0, 9 do
  rex.bind("ctrl+x>" .. n, "client.tab.goto", { index = n + 1 })
end
