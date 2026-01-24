export default function Footer() {
    return (
        <footer className="bg-white dark:bg-secondary-800 border-t border-gray-200 dark:border-secondary-700 mt-auto">
            <div className="container mx-auto px-4 py-8">
                <div className="flex flex-col md:flex-row justify-between items-center">
                    <div className="text-secondary-500 text-sm">
                        © {new Date().getFullYear()} Interview Prep Platform. All rights reserved.
                    </div>
                    <div className="flex space-x-6 mt-4 md:mt-0">
                        <a href="#" className="text-secondary-500 hover:text-primary-600 text-sm">
                            Privacy Policy
                        </a>
                        <a href="#" className="text-secondary-500 hover:text-primary-600 text-sm">
                            Terms of Service
                        </a>
                        <a href="#" className="text-secondary-500 hover:text-primary-600 text-sm">
                            Contact
                        </a>
                    </div>
                </div>
            </div>
        </footer>
    );
}
