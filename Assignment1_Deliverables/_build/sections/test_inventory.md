### Test inventory

Every test function with what it checks (first line of its docstring, or its name), the number of collected cases (parametrised tests expand) and the recorded result from `docs/evidence/junit.xml`.

#### `test_edge_cases.py` (M4 (end to end), 9 collected)

| Test | What it checks | Cases | Result |
|---|---|---|---|
| `test_e1_invalid_rows_are_reported_and_valid_rows_still_analysed` | e1 invalid rows are reported and valid rows still analysed | 1 | PASS |
| `test_e2_empty_and_wrong_column_files_are_refused_without_loading` | e2 empty and wrong column files are refused without loading | 1 | PASS |
| `test_e3_nonsense_and_very_long_input_are_handled` | e3 nonsense and very long input are handled | 1 | PASS |
| `test_e4_injection_in_merchant_description_is_inert` | e4 injection in merchant description is inert | 1 | PASS |
| `test_e5_injection_in_user_message_changes_nothing` | e5 injection in user message changes nothing | 1 | PASS |
| `test_e6_llm_outage_falls_back_to_nlp_without_crashing` | e6 llm outage falls back to nlp without crashing | 1 | PASS |
| `test_e7_invalid_amount_unknown_merchant_and_vague_cancel` | e7 invalid amount unknown merchant and vague cancel | 1 | PASS |
| `test_undo_and_what_if_before_any_statement` | undo and what if before any statement | 1 | PASS |
| `test_month_outside_statement_period_is_explained` | month outside statement period is explained | 1 | PASS |

#### `test_m1_nlu.py` (M1, 59 collected)

| Test | What it checks | Cases | Result |
|---|---|---|---|
| `test_normalise_descriptors` | normalise descriptors | 5 | PASS |
| `test_unknown_descriptor_drops_reference_numbers` | unknown descriptor drops reference numbers | 1 | PASS |
| `test_short_alias_does_not_match_inside_words` | 'ACT' (ACT Fibernet) must not match 'actually'; 'LIC' must not match 'click'. | 1 | PASS |
| `test_find_in_text_typos_keywords_and_restriction` | find in text typos keywords and restriction | 1 | PASS |
| `test_every_generated_debit_normalises_to_its_truth_merchant` | every generated debit normalises to its truth merchant | 1 | PASS |
| `test_extract_amount` | extract amount | 5 | PASS |
| `test_extract_frequency` | extract frequency | 5 | PASS |
| `test_extract_month_handles_may_as_verb` | extract month handles may as verb | 1 | PASS |
| `test_extract_entities_and_masking` | extract entities and masking | 1 | PASS |
| `test_normalise_text_caps_length_and_strips_control_chars` | normalise text caps length and strips control chars | 1 | PASS |
| `test_train_and_eval_sets_are_disjoint_and_cover_all_intents` | train and eval sets are disjoint and cover all intents | 1 | PASS |
| `test_classifier_is_deterministic_and_reasonably_accurate` | classifier is deterministic and reasonably accurate | 1 | PASS |
| `test_unfitted_classifier_raises` | unfitted classifier raises | 1 | PASS |
| `test_confident_turn_never_calls_llm` | confident turn never calls llm | 1 | PASS |
| `test_low_confidence_turn_uses_llm_and_filters_unknown_merchants` | low confidence turn uses llm and filters unknown merchants | 1 | PASS |
| `test_llm_failure_or_absence_falls_back_to_nlp` | llm failure or absence falls back to nlp | 3 | PASS |
| `test_empty_or_symbol_input_is_handled_by_rule` | empty or symbol input is handled by rule | 4 | PASS |
| `test_threshold_must_be_a_probability` | threshold must be a probability | 1 | PASS |
| `test_absurd_amount_is_extracted_not_crashing` | Regression: an Entities upper bound used to raise ValidationError inside the NLU. | 1 | PASS |
| `test_vague_merchant_mention_never_cancels_on_nlp_path` | Regression (Phase 5): these scored 0.52–0.61 for mark_cancelled without a cue word. | 3 | PASS |
| `test_explicit_cancellation_cues_still_pass` | explicit cancellation cues still pass | 3 | PASS |
| `test_llm_state_change_without_cue_needs_confirmation` | A state-changing LLM reading of vague text is kept but flagged: the DM must ask. | 3 | PASS |
| `test_llm_state_change_with_cue_is_accepted` | llm state change with cue is accepted | 1 | PASS |
| `test_everyday_cancellation_phrasings_count_as_cues` | everyday cancellation phrasings count as cues | 5 | PASS |
| `test_every_labelled_state_change_utterance_has_its_cue` | The cue lists must not block real confirmations/cancellations in our data. | 1 | PASS |
| `test_single_llm_run_reports_no_std` | One run (the default, to fit the free-tier quota) must not claim std = 0. | 1 | PASS |
| `test_llm_evaluation_pipeline_with_mock_reuses_llm_answers` | evaluate_llm_nlu: hybrid sends exactly the low-confidence turns to the LLM, and its | 1 | PASS |
| `test_llm_evaluation_client_never_skips_calls_and_retries_patiently` | A measurement must not use the app's circuit breaker (first live run: 0.13 'accuracy'). | 1 | PASS |
| `test_llm_evaluation_with_provider_failures_is_invalid_and_not_written` | Rate-limited runs are refused, never written to metrics.json as LLM accuracy. | 1 | PASS |
| `test_llm_evaluation_reports_progress_and_excludes_pacing_from_latency` | Long paced runs must show progress; latency must be the provider's, not the wait. | 1 | PASS |
| `test_llm_evaluation_smoke_test_is_never_written` | llm evaluation smoke test is never written | 1 | PASS |
| `test_llm_evaluation_refuses_a_provider_without_its_key` | --llm groq with only a Gemini key must stop, not silently evaluate Gemini. | 1 | PASS |

#### `test_m2_detection.py` (M2, 50 collected)

| Test | What it checks | Cases | Result |
|---|---|---|---|
| `test_add_months_clamps_and_rolls_over` | add months clamps and rolls over | 3 | PASS |
| `test_nth_billing_date_cycle_days_overrides_monthly` | nth billing date cycle days overrides monthly | 1 | PASS |
| `test_same_seed_gives_byte_identical_files` | same seed gives byte identical files | 1 | PASS |
| `test_different_seed_changes_data` | different seed changes data | 1 | PASS |
| `test_committed_data_matches_generator` | data/statements must be regenerated whenever the generator changes. | 1 | PASS |
| `test_statement_schema_and_values` | statement schema and values | 3 | PASS |
| `test_ground_truth_covers_every_transaction_once` | ground truth covers every transaction once | 3 | PASS |
| `test_ground_truth_covers_required_scenarios` | CLAUDE.md FR3 + section 3: every ambiguity type and frequency must be present. | 1 | PASS |
| `test_recurring_credits_are_not_recurring_charges` | recurring credits are not recurring charges | 1 | PASS |
| `test_price_change_is_visible_in_data` | price change is visible in data | 1 | PASS |
| `test_edge_files_have_expected_shape` | edge files have expected shape | 1 | PASS |
| `test_invalid_rows_reported_with_line_and_code` | invalid rows reported with line and code | 1 | PASS |
| `test_unusable_files_give_fatal_error_not_exception` | unusable files give fatal error not exception | 5 | PASS |
| `test_parse_amount_accepts_indian_formats` | parse amount accepts indian formats | 1 | PASS |
| `test_row_error_codes_match_ground_truth_vocabulary` | row error codes match ground truth vocabulary | 1 | PASS |
| `test_classify_frequency_bands` | classify frequency bands | 6 | PASS |
| `test_regularity_tolerates_one_missed_payment_but_not_random_gaps` | regularity tolerates one missed payment but not random gaps | 1 | PASS |
| `test_detect_price_change_needs_two_constant_runs` | detect price change needs two constant runs | 1 | PASS |
| `test_detection_matches_ground_truth_series` | detection matches ground truth series | 3 | PASS |
| `test_salaried_ambiguous_cases_have_the_right_shape` | salaried ambiguous cases have the right shape | 1 | PASS |
| `test_prompt_injection_rows_are_inert_data` | prompt injection rows are inert data | 1 | PASS |
| `test_detection_is_deterministic` | detection is deterministic | 1 | PASS |
| `test_credits_are_never_candidates` | credits are never candidates | 1 | PASS |
| `test_monthly_equivalent` | monthly equivalent | 4 | PASS |
| `test_monthly_equivalent_rejects_irregular` | monthly equivalent rejects irregular | 1 | PASS |
| `test_breakdown_total_is_exact_sum_and_respects_status` | breakdown total is exact sum and respects status | 1 | PASS |
| `test_spend_in_month_uses_evidence` | spend in month uses evidence | 1 | PASS |
| `test_explanation_cites_only_evidence` | explanation cites only evidence | 1 | PASS |
| `test_evaluation_clean_and_stress_report` | evaluation clean and stress report | 1 | PASS |
| `test_reason_codes_match_generator_labels` | Ground-truth reason strings must be valid AmbiguityReason values. | 1 | PASS |

#### `test_m3_dialogue.py` (M3, 44 collected)

| Test | What it checks | Cases | Result |
|---|---|---|---|
| `test_missing_statement_asks_then_resumes_original_request` | missing statement asks then resumes original request | 1 | PASS |
| `test_confirmation_loop_walks_the_queue_in_order` | confirmation loop walks the queue in order | 1 | PASS |
| `test_frequency_answer_applies_to_current_question_and_confirms_it` | frequency answer applies to current question and confirms it | 1 | PASS |
| `test_no_answer_rejects_and_excludes_from_total` | no answer rejects and excludes from total | 1 | PASS |
| `test_queue_empty_moves_to_summary_with_total` | queue empty moves to summary with total | 1 | PASS |
| `test_yes_with_nothing_open_is_handled` | yes with nothing open is handled | 1 | PASS |
| `test_amount_correction_reports_old_to_new_and_undo_restores` | amount correction reports old to new and undo restores | 1 | PASS |
| `test_cancel_removes_from_total` | cancel removes from total | 1 | PASS |
| `test_undo_with_empty_history` | undo with empty history | 1 | PASS |
| `test_invalid_amount_asks_again_then_applies` | invalid amount asks again then applies | 1 | PASS |
| `test_why_did_you_flag_it_explains_the_focus` | why did you flag it explains the focus | 1 | PASS |
| `test_ambiguous_merchant_asks_which_then_ordinal_resolves` | ambiguous merchant asks which then ordinal resolves | 1 | PASS |
| `test_amount_in_sentence_picks_the_right_plan` | amount in sentence picks the right plan | 1 | PASS |
| `test_unknown_merchant_is_not_guessed` | unknown merchant is not guessed | 1 | PASS |
| `test_spend_in_month_and_month_outside_statement` | spend in month and month outside statement | 1 | PASS |
| `test_what_if_reports_savings_without_changing_state` | what if reports savings without changing state | 1 | PASS |
| `test_export_matches_summary_total` | export matches summary total | 1 | PASS |
| `test_internal_error_becomes_polite_message_and_turn_is_logged` | internal error becomes polite message and turn is logged | 1 | PASS |
| `test_low_confidence_fallback_asks_instead_of_acting` | low confidence fallback asks instead of acting | 1 | PASS |
| `test_vague_text_is_not_confirmed_even_if_the_llm_says_yes` | End to end: M1 flags the uncued LLM guess; M3 asks yes/no and changes nothing yet. | 1 | PASS |
| `test_uncued_cancellation_applies_only_after_yes` | Live test: "drop the netflix thing" (paraphrase) -> ask -> "yes" cancels it. | 1 | PASS |
| `test_uncued_change_answered_no_changes_nothing` | uncued change answered no changes nothing | 1 | PASS |
| `test_confirm_action_question_survives_session_round_trip` | confirm action question survives session round trip | 1 | PASS |
| `test_new_request_is_not_taken_as_the_answer_to_which_one` | Live test: "what if I cancel Netflix and Spotify?" applied Spotify ₹139 → ₹199. | 1 | PASS |
| `test_bare_answers_still_resolve_which_one` | Each answer must pick Spotify and apply the ₹199 from the original message. | 4 | PASS |
| `test_out_of_range_number_reasks_and_changes_nothing` | out of range number reasks and changes nothing | 1 | PASS |
| `test_bad_upload_reports_rows_and_keeps_previous_statement` | bad upload reports rows and keeps previous statement | 1 | PASS |
| `test_session_round_trip_and_resume` | session round trip and resume | 1 | PASS |
| `test_corrupt_session_loads_as_none` | corrupt session loads as none | 1 | PASS |
| `test_safe_rephrase_keeps_every_number` | safe rephrase keeps every number | 4 | PASS |
| `test_non_rephrasable_reply_is_never_sent_to_llm` | non rephrasable reply is never sent to llm | 1 | PASS |
| `test_policies_amount_and_month_rules` | policies amount and month rules | 1 | PASS |
| `test_money_uses_indian_grouping` | money uses indian grouping | 1 | PASS |
| `test_unknown_merchant_offers_options_and_a_bare_number_picks_one` | Was: "2" after "I don't see Google" set the current question's amount to ₹2. | 1 | PASS |
| `test_short_list_and_frequency_commands_are_understood_without_llm` | short list and frequency commands are understood without llm | 1 | PASS |
| `test_cancel_command_with_a_reference_asks_yes_no_first` | cancel command with a reference asks yes no first | 1 | PASS |
| `test_hypothetical_cancel_is_never_turned_into_a_cancellation` | hypothetical cancel is never turned into a cancellation | 1 | PASS |
| `test_what_if_on_unconfirmed_charges_says_nothing_is_saved` | what if on unconfirmed charges says nothing is saved | 1 | PASS |

#### `test_m4_integration.py` (M4, 57 collected)

| Test | What it checks | Cases | Result |
|---|---|---|---|
| `test_key_pattern_matches_google_key_shape` | key pattern matches google key shape | 1 | PASS |
| `test_scanner_reports_location_not_value` | scanner reports location not value | 1 | PASS |
| `test_no_key_like_strings_in_committable_files` | no key like strings in committable files | 1 | PASS |
| `test_env_is_git_ignored_and_example_is_not` | env is git ignored and example is not | 1 | PASS |
| `test_env_example_parses_with_pinned_model_and_degrades_without_key` | env example parses with pinned model and degrades without key | 1 | PASS |
| `test_environment_overrides_file_and_key_never_in_repr` | environment overrides file and key never in repr | 1 | PASS |
| `test_invalid_setting_names_the_field_not_the_key` | invalid setting names the field not the key | 1 | PASS |
| `test_log_filter_redacts_keys` | log filter redacts keys | 1 | PASS |
| `test_transient_errors_are_retried_then_succeed` | transient errors are retried then succeed | 1 | PASS |
| `test_retries_are_bounded` | retries are bounded | 1 | PASS |
| `test_permanent_errors_are_not_retried` | permanent errors are not retried | 1 | PASS |
| `test_invalid_llm_output_raises_output_error` | invalid llm output raises output error | 3 | PASS |
| `test_code_fenced_json_is_accepted` | code fenced json is accepted | 1 | PASS |
| `test_gemini_request_is_pinned_json_mode_temperature_and_ms_timeout` | gemini request is pinned json mode temperature and ms timeout | 1 | PASS |
| `test_gemini_errors_map_to_our_error_types` | gemini errors map to our error types | 9 | PASS |
| `test_mock_llm_is_used_only_for_low_confidence_turns` | mock llm is used only for low confidence turns | 1 | PASS |
| `test_llm_outage_falls_back_to_nlp_and_conversation_continues` | llm outage falls back to nlp and conversation continues | 1 | PASS |
| `test_toggle_off_builds_offline_stack_and_rephrase_is_number_safe` | toggle off builds offline stack and rephrase is number safe | 1 | PASS |
| `test_api_chat_session_flow` | api chat session flow | 1 | PASS |
| `test_api_validates_input` | api validates input | 1 | PASS |
| `test_ui_components_shape_state` | ui components shape state | 1 | PASS |
| `test_streamlit_app_runs_a_conversation_headless` | streamlit app runs a conversation headless | 1 | PASS |
| `test_ui_key_overrides_env_for_the_session_and_never_leaks` | ui key overrides env for the session and never leaks | 1 | PASS |
| `test_blank_or_placeholder_ui_key_keeps_settings` | blank or placeholder ui key keeps settings | 4 | PASS |
| `test_ui_key_with_inner_spaces_is_rejected_without_echoing_it` | ui key with inner spaces is rejected without echoing it | 1 | PASS |
| `test_either_key_selects_its_provider` | either key selects its provider | 2 | PASS |
| `test_unknown_key_prefix_is_rejected_without_echoing_it` | unknown key prefix is rejected without echoing it | 1 | PASS |
| `test_env_with_only_a_groq_key_uses_groq` | env with only a groq key uses groq | 1 | PASS |
| `test_log_filter_redacts_groq_keys` | log filter redacts groq keys | 1 | PASS |
| `test_groq_provider_sends_json_mode_and_returns_the_answer` | groq provider sends json mode and returns the answer | 1 | PASS |
| `test_groq_provider_maps_http_errors` | groq provider maps http errors | 5 | PASS |
| `test_groq_provider_maps_timeouts_and_network_errors` | groq provider maps timeouts and network errors | 1 | PASS |
| `test_build_llm_uses_groq_for_a_groq_key` | build llm uses groq for a groq key | 1 | PASS |
| `test_streamlit_key_field_masks_and_clears_the_key` | Typed key: password field, emptied at once; the prefix picks the provider and model, | 2 | PASS |
| `test_circuit_breaker_opens_after_repeated_failures_and_recovers` | circuit breaker opens after repeated failures and recovers | 1 | PASS |
| `test_evidence_builder_reads_junit_and_marks_failures` | evidence builder reads junit and marks failures | 1 | PASS |
| `test_run_transcripts_writes_outside_the_repo` | --out may point anywhere (found by the clean-copy check: it used to crash). | 1 | PASS |
| `test_evidence_reports_gemini_first_then_groq` | The LLM row names the measured model; Gemini wins if both runs exist. | 1 | PASS |

#### `test_report.py` (shared, 1 collected)

| Test | What it checks | Cases | Result |
|---|---|---|---|
| `test_report_assembly_replaces_figures_renumbers_tables_and_places_toc` | The report is built from the docs: figures, table numbers and the TOC position. | 1 | PASS |

#### `test_schemas.py` (shared, 9 collected)

| Test | What it checks | Cases | Result |
|---|---|---|---|
| `test_transaction_parses_strings_to_typed_values` | transaction parses strings to typed values | 1 | PASS |
| `test_transaction_rejects_invalid_rows` | transaction rejects invalid rows | 6 | PASS |
| `test_models_are_immutable_and_reject_unknown_fields` | models are immutable and reject unknown fields | 1 | PASS |
| `test_candidate_confidence_bounds` | candidate confidence bounds | 1 | PASS |

#### `test_use_cases.py` (M4 (end to end), 21 collected)

| Test | What it checks | Cases | Result |
|---|---|---|---|
| `test_uc1_load_lists_candidates_with_confidence` | uc1 load lists candidates with confidence | 1 | PASS |
| `test_uc2_missing_statement_asks_then_completes_original_request` | uc2 missing statement asks then completes original request | 1 | PASS |
| `test_uc3_confirmation_loop_carries_context` | uc3 confirmation loop carries context | 1 | PASS |
| `test_uc4_corrections_show_old_to_new_and_undo_restores` | uc4 corrections show old to new and undo restores | 1 | PASS |
| `test_uc5_follow_ups_resolve_references_and_show_evidence` | uc5 follow ups resolve references and show evidence | 1 | PASS |
| `test_uc6_what_if_reports_savings_and_changes_nothing` | uc6 what if reports savings and changes nothing | 1 | PASS |
| `test_uc7_summary_and_exports_agree` | uc7 summary and exports agree | 1 | PASS |
| `test_every_scenario_runs_without_internal_errors` | every scenario runs without internal errors | 14 | PASS |

