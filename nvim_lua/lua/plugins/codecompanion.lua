return {
  {
    'olimorris/codecompanion.nvim',
    event = 'VeryLazy',
    dependencies = {
      'nvim-lua/plenary.nvim',
      'nvim-treesitter/nvim-treesitter',
      'j-hui/fidget.nvim',
    },
    opts = {
      interactions = {
        chat = {
          adapter = 'openrouter',
          tools = {
            ['run_command'] = {
              opts = {
                protect = true,
              },
            },
          },
        },
        inline = {
          adapter = 'openrouter',
        },
        shared = {
          keymaps = {
            always_accept = {
              modes = { n = 'gda' },
            },
            accept_change = {
              modes = { n = 'gdo' },
            },
            reject_change = {
              modes = { n = 'gdr' },
            },
          },
        },
      },
      adapters = {
        http = {
          -- opts = {
          --   proxy = 'http://127.0.0.1:8080',
          --   allow_insecure = true,
          -- },
          openrouter = function()
            return require('codecompanion.adapters').extend('openrouter', {
              schema = {
                preset = { default = 'email-copywriter' },
              },
            })
          end,
        },
      },
      display = {
        chat = {
          window = {
            layout = 'float',
          },
        },
      },
      opts = {
        stream = true,
        log_level = 'DEBUG', -- or "TRACE"
      },
      prompt_library = {
        markdown = {
          dirs = {
            '~/src/dotfiles/nvim_lua/lua/plugins/codecompanion/prompts',
          },
        },
      },
      mcp = {
        servers = {
          ['mcpls'] = {
            cmd = { 'mcpls' },
          },
        },
      },
      extensions = {},
    },
    config = function(_, opts)
      require('codecompanion').setup(opts)
      require('plugins.codecompanion.fidget-spinner'):init()
    end,
  },
}
