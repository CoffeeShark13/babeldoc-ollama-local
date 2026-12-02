"""Apply the local GUI's output budget without editing the installed BabelDOC package."""

OUTPUT_LIMITS = (2048, 4096, 8192, 10000, 16384, 50000)
DEFAULT_OUTPUT_LIMIT = 50000


def parse_output_limit(value):
    value = int(value)
    if value not in OUTPUT_LIMITS:
        raise ValueError("Unsupported output token limit")
    return value


def install_output_budget(cli, limit):
    limit = parse_output_limit(limit)
    base_translator = cli.OpenAITranslator

    class BudgetTranslator(base_translator):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            # Cached empty/truncated results from a different budget must not be
            # reused for this request setting.
            self.add_cache_impact_parameters("local_max_output_tokens", limit)
            original_create = self.client.chat.completions.create

            def create_with_budget(*call_args, **call_kwargs):
                call_kwargs["max_tokens"] = limit
                return original_create(*call_args, **call_kwargs)

            self.client.chat.completions.create = create_with_budget

    cli.OpenAITranslator = BudgetTranslator
