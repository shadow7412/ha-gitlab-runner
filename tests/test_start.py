import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import tomlkit

spec=importlib.util.spec_from_file_location('start',Path(__file__).parents[1]/'ha_gitlab_deploy/app/start.py')
start=importlib.util.module_from_spec(spec)
spec.loader.exec_module(start)

class StartTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)/'runner'
        self.options={'gitlab_url':'https://gitlab.example.invalid','runner_token':'glrt-test-fixture'}
        self.calls=[]
    def tearDown(self):
        self.temp.cleanup()
    def register(self,args,**kwargs):
        self.calls.append((args,kwargs))
        config=Path(args[args.index('--config')+1])
        config.write_text('concurrent = 1\n\n[[runners]]\n  name = "fixture"\n  url = "https://gitlab.example.invalid"\n  token = "glrt-fixture-rotated"\n  executor = "shell"\n')
        (config.parent/'.runner_system_id').write_text('synthetic system id')
    def test_registration_and_restart(self):
        args,env=start.configure(self.options,self.root,run=self.register)
        self.assertEqual(1,len(self.calls))
        register_args,kwargs=self.calls[0]
        self.assertNotIn(self.options['runner_token'],' '.join(register_args))
        self.assertEqual(kwargs['env']['CI_SERVER_TOKEN'],self.options['runner_token'])
        self.assertNotIn('SUPERVISOR_TOKEN',env)
        self.assertNotIn('CI_SERVER_TOKEN',env)
        self.assertEqual(args[1],'run')
        self.assertEqual((self.root/'config.toml').stat().st_mode & 0o777,0o600)
        start.configure(self.options,self.root,run=self.register)
        self.assertEqual(1,len(self.calls))
    def test_changed_options_and_failed_registration(self):
        start.configure(self.options,self.root,run=self.register)
        change=dict(self.options,runner_token='glrt-new-fixture')
        def fail(*args,**kwargs):
            raise subprocess.CalledProcessError(1,args[0])
        with self.assertRaises(subprocess.CalledProcessError):
            start.configure(change,self.root,run=fail)
        self.assertEqual(tomlkit.parse((self.root/'config.toml').read_text())['runners'][0]['token'],'glrt-fixture-rotated')
        start.configure(change,self.root,run=self.register)
        self.assertEqual(2,len(self.calls))
    def test_clone_override_changes_without_registration(self):
        start.configure(self.options,self.root,run=self.register)
        config=self.root/'config.toml'
        original=config.read_text()
        clone=dict(self.options,clone_url='http://gitlab.lan:9080')
        start.configure(clone,self.root,run=self.register)
        parsed=tomlkit.parse(config.read_text())['runners'][0]
        self.assertEqual(parsed['clone_url'],clone['clone_url'])
        self.assertEqual(parsed['token'],'glrt-fixture-rotated')
        self.assertEqual(parsed['url'],self.options['gitlab_url'])
        self.assertEqual((config.stat().st_mode & 0o777),0o600)
        self.assertEqual((self.root/'.runner_system_id').read_text(),'synthetic system id')
        self.assertEqual(len(self.calls),1)
        start.configure(clone,self.root,run=self.register)
        self.assertEqual(len(self.calls),1)
        start.configure(dict(self.options,clone_url=None),self.root,run=self.register)
        self.assertEqual(tomlkit.parse(config.read_text()),tomlkit.parse(original))
        self.assertEqual(len(self.calls),1)
    def test_clone_override_new_registration(self):
        start.configure(dict(self.options,clone_url='https://clone.example.invalid'),self.root,run=self.register)
        self.assertEqual(tomlkit.parse((self.root/'config.toml').read_text())['runners'][0]['clone_url'],'https://clone.example.invalid')
    def test_no_extra_permissions(self):
        import yaml
        config=yaml.safe_load((Path(__file__).parents[1]/'ha_gitlab_deploy/config.yaml').read_text())
        self.assertEqual(config['map'],[{'type':'homeassistant_config','read_only':False}])
        for key in ('privileged','full_access','docker_api','hassio_api','homeassistant_api','host_network','host_pid'):
            self.assertFalse(config.get(key))
        self.assertEqual(set(config['options']),{'gitlab_url','runner_token'})
        self.assertEqual(config['schema']['clone_url'],'url?')
        self.assertNotIn('clone_url',config['options'])  # Supervisor treats null defaults as required
