import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

from cli import knowledge


class DellKnowledgeTests(unittest.TestCase):
    def test_bundled_section_does_not_read_external_configuration(self):
        with patch.object(knowledge, 'configured_root', side_effect=AssertionError):
            hits = knowledge.execute(Namespace(knowledge_action='search', section='dell',
                                               query='validate', limit=4, context=0))
            self.assertTrue(hits)
            hit = hits[0]
            self.assertEqual(hit['relative_path'], 'dell/agent-workflows.md')
            result = knowledge.execute(Namespace(knowledge_action='show',
                                                path=Path(hit['relative_path']),
                                                line=hit['line'], lines=1))
            self.assertEqual(result['excerpt'], hit['excerpt'])

    def test_default_search_works_without_external_pack(self):
        with patch.object(knowledge, 'configured_root', return_value=None):
            result = knowledge.execute(Namespace(knowledge_action='search', section='all',
                                                 root=None, query='validate', limit=4, context=0))
            self.assertEqual({hit['relative_path'].split('/')[0] for hit in result}, {'dell'})

    def test_external_docs_keep_namespace_and_merged_search_is_bounded(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            folder = root / 'knowledge'
            folder.mkdir()
            (folder / 'external.md').write_text('validate', encoding='utf-8')
            self.assertEqual(knowledge.search(root, 'validate', 'knowledge', 2, 0,
                                              local_root=knowledge.DELL_DOCS)[0]['relative_path'],
                             'knowledge/external.md')
            hits = knowledge.search(root, 'validate', 'all', 2, 0, local_root=knowledge.DELL_DOCS)
            self.assertEqual([hit['relative_path'] for hit in hits],
                             ['dell/agent-workflows.md', 'knowledge/external.md'])

    def test_dell_show_refuses_to_leave_its_section(self):
        with self.assertRaises(ValueError):
            knowledge.show(None, Path('dell/../../AUDIT.md'), 1, 1, local_root=knowledge.DELL_DOCS)


if __name__ == '__main__':
    unittest.main()
