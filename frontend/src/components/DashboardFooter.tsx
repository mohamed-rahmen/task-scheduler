import {Code, Briefcase} from 'lucide-react'

export default function DashboardFooter() {
    return (
        <footer className="dashboard-footer">
            <div className="footer-author">
                <p>Designed & Developed by</p>
                <strong>Mohammad Abd El Rahman</strong>
            </div>

            <div className="footer-links">
                <a
                    href="https://github.com/mohamed-rahmen/task-scheduler"
                    target="_blank"
                    rel="noopener noreferrer"
                >
                    <Code size={18}/>
                    Source Code
                </a>

                <a
                    href="https://www.linkedin.com/in/mohamed-abd-alrahmen/"
                    target="_blank"
                    rel="noopener noreferrer"
                >
                    <Briefcase size={18}/>
                    LinkedIn
                </a>
            </div>
        </footer>
    )
}