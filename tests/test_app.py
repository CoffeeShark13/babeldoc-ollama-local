import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app as gui
import pymupdf
import httpx


class LocalGuiTests(unittest.TestCase):
    def setUp(self):
        self.storage = tempfile.TemporaryDirectory(dir=ROOT / "runtime")
        self.assertTrue(Path(self.storage.name).resolve().is_relative_to((ROOT / "runtime").resolve()))
        self.data_patch = patch.object(gui, "DATA", Path(self.storage.name))
        self.jobs_patch = patch.object(gui, "JOBS", {})
        self.process_patch = patch.object(gui, "PROCESSES", {})
        self.model_patch = patch.object(gui, "local_models", return_value=[{"name": "gemma4:12b"}])
        self.request_patch = patch.object(gui, "ollama_request", return_value={})
        self.thread_patch = patch.object(gui.threading.Thread, "start")
        self.queue_patch = patch.object(gui, "QUEUE_RUNNING", False)
        for p in [self.data_patch,self.jobs_patch,self.process_patch,self.model_patch,self.request_patch,
                  self.thread_patch,self.queue_patch]:
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.storage.cleanup)
        self.client = gui.app.test_client()
        self.headers = {"X-Local-Token": gui.TOKEN}
        self.base = "http://127.0.0.1:7860"
        with pymupdf.open() as doc:
            doc.new_page().insert_text((50,70), "A simple document for translation.")
            self.pdf = doc.tobytes()

    def get(self, path, **kwargs):
        return self.client.get(path, base_url=self.base, headers=self.headers, **kwargs)

    def submit(self, **overrides):
        data = dict(file=(io.BytesIO(self.pdf), "測試.pdf"), model="gemma4:12b", pages="1", layout="side-by-side")
        data.update(overrides)
        return self.client.post("/api/jobs", base_url=self.base, headers=self.headers, data=data)

    def test_rejects_missing_token(self):
        self.assertEqual(self.client.get("/api/jobs", base_url=self.base).status_code,403)

    def test_rejects_foreign_origin(self):
        headers = {**self.headers,"Origin":"https://unrelated.example"}
        self.assertEqual(self.client.get("/api/jobs",base_url=self.base,headers=headers).status_code,403)

    def test_rejects_dns_rebinding_host(self):
        self.assertEqual(self.client.get("/",base_url="http://attacker.example:7860").status_code,403)

    def test_rejects_malformed_port(self):
        response = self.client.get("/",base_url=self.base,headers={"Host":"localhost:bad"})
        self.assertEqual(response.status_code,403)

    def test_rejects_cross_site_navigation(self):
        response = self.client.get("/api/jobs",base_url=self.base,headers={**self.headers,"Sec-Fetch-Site":"cross-site"})
        self.assertEqual(response.status_code,403)

    def test_rejects_non_loopback_client(self):
        self.assertEqual(self.client.get("/",base_url=self.base,environ_overrides={"REMOTE_ADDR":"192.168.1.2"}).status_code,403)

    def test_rejects_non_pdf(self):
        self.assertEqual(self.submit(file=(io.BytesIO(b"not pdf"),"fake.pdf")).status_code,400)

    def test_rejects_invalid_page_ranges(self):
        for pages in ["0","2","3-1","1;whoami","-1","1-99999"]:
            with self.subTest(pages=pages):
                self.assertEqual(self.submit(pages=pages).status_code,400)

    def test_output_budget_is_validated_and_saved(self):
        for value in ["0", "99999999", "abc", "8192;whoami"]:
            with self.subTest(value=value):
                self.assertEqual(self.submit(max_output_tokens=value).status_code,400)
        response=self.submit(max_output_tokens="50000")
        self.assertEqual(response.status_code,202)
        self.assertEqual(response.json["max_output_tokens"],50000)

    def test_reasoning_mode_is_validated_and_saved(self):
        self.assertEqual(self.submit(reasoning="unsupported").status_code,400)
        response=self.submit(reasoning="enabled")
        self.assertEqual(response.status_code,202)
        self.assertEqual(response.json["reasoning"],"enabled")

    def test_rejects_unlisted_model(self):
        self.assertEqual(self.submit(model="unknown-cloud").status_code,400)

    def test_model_probe_uses_selected_languages(self):
        self.request_patch.stop()
        with patch.object(gui, "ollama_request", return_value={"message": {"content": "translated"}}) as call:
            for source, target in [("en", "zh-TW"), ("zh-TW", "en"), ("en", "ja"), ("fr", "de")]:
                with self.subTest(source=source, target=target):
                    response = self.client.post(
                        "/api/test", base_url=self.base, headers=self.headers,
                        json={"model": "gemma4:12b", "lang_in": source, "lang_out": target},
                    )
                    self.assertEqual(response.status_code, 200)
                    messages = call.call_args.kwargs["json"]["messages"]
                    self.assertIn(f"from {gui.LANGUAGES[source]} ({source})", messages[0]["content"])
                    self.assertIn(f"into {gui.LANGUAGES[target]} ({target})", messages[0]["content"])
                    self.assertEqual(messages[1]["content"], gui.TEST_SENTENCES[source])
                    self.assertEqual("terminology used in Taiwan" in messages[0]["content"], target == "zh-TW")

    def test_model_probe_rejects_unsupported_languages(self):
        with patch.object(gui, "verified_model") as verify:
            response = self.client.post(
                "/api/test", base_url=self.base, headers=self.headers,
                json={"model": "gemma4:12b", "lang_out": "unsupported"},
            )
            verify.assert_not_called()
        self.assertEqual(response.status_code, 400)

    def test_worker_receives_saved_language_selection(self):
        for source, target in [("en", "zh-TW"), ("zh-TW", "en"), ("en", "ja")]:
            with self.subTest(source=source, target=target):
                response = self.submit(lang_in=source, lang_out=target)
                self.assertEqual(response.status_code, 202)
                job = response.json
                with patch.object(gui.subprocess, "Popen", side_effect=OSError("test process unavailable")) as launch:
                    gui.run_job(job["id"])
                args = launch.call_args.args[0]
                self.assertEqual(args[args.index("--lang-in") + 1], source)
                self.assertEqual(args[args.index("--lang-out") + 1], target)
                prompt = args[args.index("--custom-system-prompt") + 1]
                self.assertIn(f"from {gui.LANGUAGES[source]} ({source})", prompt)
                self.assertIn(f"into {gui.LANGUAGES[target]} ({target})", prompt)
                self.assertEqual("terminology used in Taiwan" in prompt, target == "zh-TW")

    def test_rejects_cloud_model_alias(self):
        self.request_patch.stop()
        with patch.object(gui,"ollama_request",return_value={"remote_host":"https://ollama.com"}):
            self.assertEqual(self.submit().status_code,400)

    def test_rejects_password_protected_pdf(self):
        with pymupdf.open(stream=self.pdf,filetype="pdf") as pdf:
            encrypted=pdf.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256,owner_pw="owner-test",user_pw="user-test")
        self.assertEqual(self.submit(file=(io.BytesIO(encrypted),"locked.pdf")).status_code,400)

    def test_queued_cancel_keeps_running_model_and_renumbers_waiting_jobs(self):
        first = self.submit().json
        self.assertTrue((gui.DATA / first["id"] / "input.pdf").is_file())
        self.assertEqual(first["filename"], "測試.pdf")
        gui.JOBS[first["id"]]["status"] = "running"
        gui.PROCESSES[first["id"]] = process = Mock()
        second = self.submit(layout="alternating").json
        third = self.submit().json
        self.assertEqual((second["queue_position"], third["queue_position"]), (1, 2))
        gui.threading.Thread.start.assert_called_once()
        before = self.get(f"/api/jobs?page=1&selected={third['id']}").json
        self.assertEqual(before["active_job"]["id"], first["id"])
        self.assertEqual([j["id"] for j in before["queue"]], [second["id"], third["id"]])
        self.assertEqual(before["selected_job"]["queue_position"], 2)
        self.assertNotIn("logs", before["queue"][0])
        with patch.object(gui, "ollama_request") as unload:
            response = self.client.post(f"/api/jobs/{second['id']}/cancel",
                                        base_url=self.base, headers=self.headers)
            self.assertEqual(response.json["status"], "cancelled")
            unload.assert_not_called()
            process.terminate.assert_not_called()
        self.assertEqual(self.get(f"/api/jobs/{third['id']}").json["queue_position"], 1)
        self.assertEqual(self.get("/api/jobs?page=1").json["active_job"]["id"], first["id"])

    def test_stale_remove_waiting_action_cannot_kill_just_started_worker(self):
        job = self.submit().json
        gui.JOBS[job["id"]]["status"] = "running"
        gui.PROCESSES[job["id"]] = process = Mock()
        response = self.client.post(f"/api/jobs/{job['id']}/cancel", base_url=self.base,
                                    headers=self.headers, json={"expected_status": "queued"})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(gui.JOBS[job["id"]]["status"], "running")
        process.terminate.assert_not_called()

    def test_finished_history_does_not_page_out_results_while_batch_is_pending(self):
        completed = self.submit().json
        gui.JOBS[completed["id"]]["status"] = "completed"
        active = self.submit().json
        gui.JOBS[active["id"]]["status"] = "running"
        waiting = [self.submit().json for _ in range(6)]
        data = self.get(f"/api/jobs?page=1&history=finished&selected={waiting[-1]['id']}").json
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["jobs"][0]["id"], completed["id"])
        self.assertEqual(data["selected_job"]["queue_position"], 6)
        self.assertEqual(data["active_job"]["id"], active["id"])
        self.assertEqual(len(data["queue"]), 6)

    def test_queue_resumes_in_order_after_restart_and_skips_interrupted_or_failed_jobs(self):
        # Force ties to check that the persisted order does not depend on UUIDs.
        with patch.object(gui, "now", return_value="2026-12-01T00:00:00+00:00"):
            first, broken, removed, next_job, last = [self.submit().json for _ in range(5)]
        gui.JOBS[first["id"]]["status"] = "running"
        gui.persist(gui.JOBS[first["id"]])
        (gui.DATA / broken["id"] / "input.pdf").unlink()
        gui.JOBS[removed["id"]]["model"] = "removed-model"
        gui.persist(gui.JOBS[removed["id"]])
        gui.JOBS.clear()
        gui.QUEUE_RUNNING = False
        gui.threading.Thread.start.reset_mock()
        gui.read_saved_jobs()
        gui.threading.Thread.start.assert_called_once()
        self.assertEqual(gui.JOBS[first["id"]]["status"], "interrupted")
        self.assertEqual([j["id"] for j in self.get("/api/jobs?page=1").json["queue"]],
                         [broken["id"], removed["id"], next_job["id"], last["id"]])
        launched = []
        def launch(args, cwd, **kwargs):
            self.assertFalse(gui.PROCESSES)
            launched.append(cwd.name)
            if cwd.name == next_job["id"]:
                raise OSError("simulated launch failure")
            for kind in ("mono", "dual"):
                (cwd / "output" / f"result.{kind}.pdf").write_bytes(self.pdf)
            process = Mock(stdout=io.StringIO(""))
            process.wait.return_value = 0
            return process
        with patch.object(gui.subprocess, "Popen", side_effect=launch):
            gui.drain_queue()
        self.assertEqual(launched, [next_job["id"], last["id"]])
        for job in [broken, removed, next_job]:
            self.assertEqual(gui.JOBS[job["id"]]["status"], "failed")
        self.assertEqual(gui.JOBS[last["id"]]["status"], "completed")
        self.assertFalse(gui.QUEUE_RUNNING)
        self.assertFalse(gui.PROCESSES)
        self.assertEqual(self.get("/api/jobs?page=1").json["queue"], [])
        self.submit()
        self.assertEqual(gui.threading.Thread.start.call_count, 2)

    def test_queue_continues_only_after_cancelled_worker_is_unloaded(self):
        first = self.submit().json
        second = self.submit().json
        events = []
        def stop_then_report():
            with patch.object(gui, "ollama_request", return_value={"done": True}) as unload:
                response = self.client.post(f"/api/jobs/{first['id']}/cancel",
                                            base_url=self.base, headers=self.headers)
                self.assertTrue(response.json["model_unloaded"])
                unload.assert_called_once()
                events.append("unloaded")
            yield '@@progress {"stage":"late","overall_progress":99}\n'
        def launch(args, cwd, **kwargs):
            events.append(cwd.name)
            process = Mock()
            process.poll.return_value = None
            process.wait.return_value = 1
            process.stdout = stop_then_report() if cwd.name == first["id"] else io.StringIO("")
            return process
        with patch.object(gui.subprocess, "Popen", side_effect=launch):
            gui.drain_queue()
        self.assertEqual(events, [first["id"], "unloaded", second["id"]])
        self.assertEqual(gui.JOBS[first["id"]]["status"], "cancelled")
        self.assertEqual(gui.JOBS[second["id"]]["status"], "failed")

    def test_proofread_option_is_validated_and_applied_to_each_worker(self):
        self.assertEqual(self.submit(proofread="bad").status_code, 400)
        self.assertFalse(self.submit().json["proofread"])
        self.assertTrue(self.submit(proofread="true").json["proofread"])
        with patch.object(gui.subprocess, "Popen", side_effect=OSError("no worker")) as launch:
            gui.drain_queue()
        self.assertEqual(["--local-proofread" in call.args[0] for call in launch.call_args_list],
                         [False, True])

    def test_updates_prevent_queue_race(self):
        with patch.dict(gui.app.config, {"UPDATE_IN_PROGRESS": True}):
            self.assertEqual(self.submit().status_code, 409)
            self.assertEqual(self.get("/api/jobs?page=1").json["queue"], [])
            gui.threading.Thread.start.assert_not_called()

    def test_outputs_not_available_before_completion(self):
        job=self.submit().json
        self.assertEqual(self.get(f"/files/{job['id']}/input.pdf").status_code,404)

    def test_stop_waits_for_worker_before_unloading_its_model(self):
        job = self.submit().json
        process = Mock()
        process.poll.return_value = None
        gui.PROCESSES[job["id"]] = process
        gui.JOBS[job["id"]]["status"] = "running"
        self.request_patch.stop()
        def unload(method, path, **kwargs):
            process.terminate.assert_called_once()
            process.wait.assert_called_once_with(timeout=10)
            self.assertEqual((method, path), ("POST", "/api/generate"))
            self.assertEqual(kwargs["json"], {"model": job["model"], "keep_alive": 0, "stream": False})
            return {"done": True, "done_reason": "unload"}
        with patch.object(gui, "ollama_request", side_effect=unload) as call:
            response = self.client.post(f"/api/jobs/{job['id']}/cancel", base_url=self.base, headers=self.headers)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json["status"], "cancelled")
            self.assertTrue(response.json["model_unloaded"])
            self.client.post(f"/api/jobs/{job['id']}/cancel", base_url=self.base, headers=self.headers)
            call.assert_called_once()

    def test_stop_reports_when_ollama_cannot_unload_model(self):
        job = self.submit().json
        gui.JOBS[job["id"]]["status"] = "running"
        self.request_patch.stop()
        with patch.object(gui, "ollama_request", side_effect=httpx.ConnectError("Ollama unavailable")):
            response = self.client.post(f"/api/jobs/{job['id']}/cancel", base_url=self.base, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["status"], "cancelled")
        self.assertFalse(response.json["model_unloaded"])
        self.assertIn("模型卸載未完成", response.json["message"])

    def test_late_worker_progress_does_not_overwrite_stopped_status(self):
        job = self.submit().json
        process = Mock()
        process.wait.return_value = -15
        def late_progress():
            gui.JOBS[job["id"]].update(status="cancelled", stage="已停止", message="已停止翻譯並卸載模型。")
            yield '@@progress {"stage":"Translate Paragraphs","overall_progress":99}\n'
        process.stdout = late_progress()
        with patch.object(gui.subprocess, "Popen", return_value=process):
            gui.run_job(job["id"])
        saved = gui.JOBS[job["id"]]
        self.assertEqual(saved["status"], "cancelled")
        self.assertEqual(saved["stage"], "已停止")
        self.assertEqual(saved["message"], "已停止翻譯並卸載模型。")

    def test_history_pages_include_records_beyond_the_legacy_limit(self):
        for number in range(43):
            job_id = f"{number:032x}"
            gui.JOBS[job_id] = {"id": job_id, "created": f"2026-12-01T00:{number:02d}:00+00:00", "status": "completed"}
        records = []
        for page in range(1, 10):
            result = self.get(f"/api/jobs?page={page}").json
            self.assertEqual(result["page"], page)
            self.assertEqual(result["pages"], 9)
            self.assertEqual(result["total"], 43)
            self.assertLessEqual(len(result["jobs"]), 5)
            records.extend(job["id"] for job in result["jobs"])
        self.assertEqual(records, [f"{number:032x}" for number in reversed(range(43))])
        self.assertEqual(len(self.get("/api/jobs").json["jobs"]), 30)
        self.assertEqual(self.get("/api/jobs?page=99").json["page"], 9)

    def test_history_paging_preserves_active_and_selected_jobs(self):
        for number in range(12):
            job_id = f"{number:032x}"
            gui.JOBS[job_id] = {"id": job_id, "created": f"2026-12-01T00:{number:02d}:00+00:00", "status": "completed"}
        running_id = f"{11:032x}"
        selected_id = f"{0:032x}"
        gui.JOBS[running_id]["status"] = "running"
        result = self.get(f"/api/jobs?page=2&selected={selected_id}").json
        self.assertNotIn(running_id, [job["id"] for job in result["jobs"]])
        self.assertEqual(result["active_job"]["id"], running_id)
        self.assertEqual(result["selected_job"]["id"], selected_id)

    def test_history_pagination_handles_empty_and_invalid_pages(self):
        result = self.get("/api/jobs?page=5").json
        self.assertEqual(result["jobs"], [])
        self.assertEqual((result["page"], result["pages"], result["total"]), (1, 1, 0))
        for value in ("0", "-1", "abc", "1.5", ""):
            with self.subTest(value=value):
                self.assertEqual(self.get("/api/jobs?page=" + value).status_code, 400)

    def test_preview_renders_only_completed_outputs_and_checks_page(self):
        job=self.submit().json
        folder=gui.DATA/job["id"]/"output"
        folder.mkdir()
        (folder/"test.mono.pdf").write_bytes(self.pdf)
        output={"name":"test.mono.pdf","kind":"mono","pages":1}
        gui.JOBS[job["id"]].update(status="completed",outputs=[output])
        with self.get(f"/preview/{job['id']}/test.mono.pdf/1.png") as image:
            self.assertEqual(image.status_code,200)
            self.assertEqual(image.mimetype,"image/png")
            self.assertTrue(image.data.startswith(b"\x89PNG"))
        self.assertEqual(self.get(f"/preview/{job['id']}/test.mono.pdf/2.png").status_code,404)
        self.assertEqual(self.get(f"/preview/{job['id']}/input.pdf/1.png").status_code,404)

    def test_security_headers_and_local_assets(self):
        response=self.get("/")
        self.assertEqual(response.status_code,200)
        self.assertIn("frame-ancestors 'self'",response.headers["Content-Security-Policy"])
        self.assertEqual(response.headers["Cache-Control"],"no-store")
        self.assertNotIn("Access-Control-Allow-Origin",response.headers)
        for path in ["/static/app.js","/static/style.css"]:
            with self.get(path) as asset:
                self.assertEqual(asset.status_code,200)

    def test_transient_checkpoint_lock_is_retried(self):
        job=self.submit().json
        job["progress"]=42
        original=Path.replace
        attempts=[]
        def temporarily_locked(source,target):
            attempts.append(source)
            if len(attempts)==1:
                raise PermissionError(5,"File temporarily locked")
            return original(source,target)
        with patch.object(Path,"replace",temporarily_locked):
            gui.persist(job)
        self.assertEqual(len(attempts),2)
        saved=json.loads((gui.DATA/job["id"]/"job.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["progress"],42)

    def test_locked_checkpoint_keeps_recoverable_snapshot(self):
        job=self.submit().json
        job.update(status="completed",progress=100)
        with patch.object(Path,"replace",side_effect=PermissionError(5,"File locked")):
            gui.persist(job)
        self.assertEqual(len(list((gui.DATA/job["id"]).glob("job.*.tmp"))),1)
        gui.JOBS.clear()
        gui.read_saved_jobs()
        self.assertEqual(gui.JOBS[job["id"]]["status"],"completed")
        gui.persist(gui.JOBS[job["id"]])
        self.assertEqual(list((gui.DATA/job["id"]).glob("job.*.tmp")),[])

    def test_progress_checkpoints_are_throttled(self):
        job=self.submit().json
        with patch.object(gui.time,"monotonic",return_value=100):
            gui.persist(job)
        job["progress"]=50
        with patch.object(gui.time,"monotonic",return_value=101), patch.object(Path,"replace") as replace:
            gui.persist(job,progress=True)
            replace.assert_not_called()

    @unittest.skipUnless(sys.platform=="win32","Windows file sharing semantics")
    def test_windows_open_reader_does_not_abort_checkpoint(self):
        import ctypes
        from ctypes import wintypes
        job=self.submit().json
        path=gui.DATA/job["id"]/"job.json"
        kernel=ctypes.WinDLL("kernel32",use_last_error=True)
        kernel.CreateFileW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,wintypes.LPVOID,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
        kernel.CreateFileW.restype=wintypes.HANDLE
        kernel.CloseHandle.argtypes=[wintypes.HANDLE]
        handle=kernel.CreateFileW(str(path),0x80000000,3,None,3,0x80,None)
        self.assertNotEqual(handle,ctypes.c_void_p(-1).value)
        try:
            job.update(status="completed",progress=100)
            gui.persist(job)
            self.assertEqual(len(list(path.parent.glob("job.*.tmp"))),1)
        finally:
            kernel.CloseHandle(handle)
        gui.JOBS.clear()
        gui.read_saved_jobs()
        self.assertEqual(gui.JOBS[job["id"]]["progress"],100)


if __name__ == "__main__":
    unittest.main()
