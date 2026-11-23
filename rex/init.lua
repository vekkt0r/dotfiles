rex.bind("ctrl+m", "pane.send_key", { key = "enter" })

rex.action({
  name = "copy_mode",
  title = "Open Scrollback in Pager",
  run = function(ctx, args)
    -- Leave copy mode first, so the keys typed in less reach less. Queued
    -- calls run after this returns; there may be no client when run from the
    -- CLI, which makes the queue fail rather than the pager.
    pcall(rex.client.queue, "pane.copy_mode.exit")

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

-- Scrollback is Rex's copy mode: ctrl+x [ enters it, and hjkl, v, y, /, q
-- and Escape are its own defaults. Only e is ours: it opens the scrollback in
-- a pager instead of copy mode's move-to-word-end, which stays on shift+e.
rex.bind("ctrl+x>[", "pane.copy_mode.enter")
rex.bind("copy/e", "copy_mode")
rex.bind("copy/[", "client.prompt.previous")
rex.bind("copy/]", "client.prompt.next")

local function find_pane_rect(node, target_id)
  if not node then
    return nil
  end
  if node.block_id == target_id then
    return node.rect
  end
  if node.split then
    return find_pane_rect(node.split.before, target_id) or find_pane_rect(node.split.after, target_id)
  end
  return nil
end

rex.action({
  name = "hints",
  title = "Regex Hints & Copy",
  run = function(ctx, args)
    local terminal = "com.superlogical.terminal"
    local res, err = rex.block.call(terminal, "format", { format = "text", trim = true })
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

    local script = os.getenv("HOME") .. "/src/dotfiles/rex/hints.py"
    local src_size = rex.block.call(terminal, "size", { block_id = ctx.block_id })

    -- Calculate focused pane's bounds so overlay covers only this split pane
    local target_bounds = { 0.05, 0.05, 0.9, 0.9 }
    local view = rex.session.view({})
    if view and view.windows then
      for _, w in ipairs(view.windows) do
        if w.window_id == view.active_window_id then
          for _, layer in ipairs(w.layers or {}) do
            local r = find_pane_rect(layer.layout, w.focused_block_id)
            if r then
              target_bounds = r
              break
            end
          end
          break
        end
      end
    end

    local block_options = {
      command = {
        "sh",
        "-c",
        string.format("python3 %s %s %s %s; rm -f %s", script, tmp, ctx.block_id or "", ctx.session_id or "", tmp),
      },
    }

    if src_size and src_size.columns and src_size.rows then
      block_options.size = {
        columns = src_size.columns,
        rows = src_size.rows,
        cell_width_px = src_size.cell_width_px,
        cell_height_px = src_size.cell_height_px,
      }
    end

    local layer, err = rex.session.new_layer({
      bounds = target_bounds,
      focus = true,
      layout = rex.layout.block({
        flavor = "com.superlogical.terminal.shell",
        options = block_options,
      }),
    })
    if err then
      error(err, 0)
    end
  end,
})

rex.bind("ctrl+x>space", "hints")

-- tmux bindings
rex.bind("ctrl+x>c", "client.tab.new")
rex.bind("ctrl+x>n", "client.tab.next")
rex.bind("ctrl+x>p", "client.tab.previous")
rex.bind("ctrl+x>z", "pane.zoom")
for n = 0, 9 do
  rex.bind("ctrl+x>" .. n, "client.tab.goto", { index = n + 1 })
end
